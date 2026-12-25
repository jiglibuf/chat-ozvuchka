#!/usr/bin/env bash
# Установка всего окружения chat-ozvuchka: .venv, Python-зависимости, модели.
#
#   ./install.sh                     # всё + два голоса (jaina, thrall)
#   ./install.sh --voices thrall,grunt
#   ./install.sh --all-voices        # все 25 голосов Warcraft III (~3 ГБ)
#   ./install.sh --no-voices         # только база, голоса потом: ./tools/wc3 -d <голос>
#   ./install.sh --deps-only         # только venv и pip-пакеты
#
# Нужны: python3.10 (или uv), curl, ~4 ГБ на диске.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HF_ENDPOINT="${HF_ENDPOINT:-https://huggingface.co}"
TORCH_INDEX="https://download.pytorch.org/whl/cpu"
VOICES="jaina,thrall"
DEPS_ONLY=0

while (($#)); do
  case "$1" in
    -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --voices) VOICES="$2"; shift 2 ;;
    --all-voices) VOICES="all"; shift ;;
    --no-voices) VOICES=""; shift ;;
    --deps-only) DEPS_ONLY=1; shift ;;
    *) echo "неизвестный аргумент: $1" >&2; exit 2 ;;
  esac
done

log() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }

# ---------- 1. venv + зависимости ----------
command -v python3.10 >/dev/null || { echo "нет python3.10. Установите: sudo dnf install python3.10  (или uv python install 3.10)" >&2; exit 1; }
command -v gcc >/dev/null && command -v g++ >/dev/null || \
  echo "внимание: не найден gcc/g++ — pip не соберёт fairseq и pyworld (sudo dnf install gcc gcc-c++ python3.10-devel)" >&2
if command -v uv >/dev/null 2>&1; then
  log "venv через uv (Python 3.10)"
  [[ -x "$ROOT/.venv/bin/python" ]] || uv venv --python python3.10 "$ROOT/.venv"
  PIP=(uv pip install --python "$ROOT/.venv/bin/python")
else
  log "venv через python3.10 -m venv"
  [[ -x "$ROOT/.venv/bin/python" ]] || python3.10 -m venv "$ROOT/.venv"
  PIP=("$ROOT/.venv/bin/python" -m pip install)
fi

log "питон-зависимости (torch CPU + RapidOCR + RVC + ru-normalizr)"
"${PIP[@]}" --extra-index-url "$TORCH_INDEX" -r "$ROOT/requirements.txt"

if ((DEPS_ONLY)); then log "готово (--deps-only)"; exit 0; fi

# ---------- 2. модели ----------
fetch() {  # fetch <url> <dest>
  local url="$1" dest="$2" tmp="$2.part"
  [[ -s "$dest" ]] && { log "уже есть: ${dest#$ROOT/}"; return 0; }
  mkdir -p "$(dirname "$dest")"
  curl -fL --retry 5 --retry-delay 2 -C - -o "$tmp" "$url" || { rm -f "$tmp"; return 1; }
  mv "$tmp" "$dest"
}

log "модели Silero TTS (ru v5_5_ru + en v3_en)"
fetch "https://models.silero.ai/models/tts/ru/v5_5_ru.pt" "$ROOT/models/silero/v5_5_ru.pt"
fetch "https://models.silero.ai/models/tts/en/v3_en.pt" "$ROOT/models/silero/v3_en.pt"

log "служебные модели RVC (hubert_base + rmvpe)"
fetch_any() {  # fetch_any <path-on-hf> <dest>: сначала основной HF, потом зеркало
  local rel="$1" dest="$2" ep
  for ep in "$HF_ENDPOINT" "https://hf-mirror.com"; do
    fetch "${ep%/}/$rel" "$dest" && return 0
  done
  echo "не удалось скачать $rel" >&2; return 1
}
fetch_any "Daswer123/RVC_Base/resolve/main/hubert_base.pt" "$ROOT/models/rvc/hubert_base.pt"
fetch_any "Daswer123/RVC_Base/resolve/main/rmvpe.pt" "$ROOT/models/rvc/rmvpe.pt"

log "подключаю служебные модели к rvc_python"
SITE="$("$ROOT/.venv/bin/python" -c 'import rvc_python, pathlib; print(pathlib.Path(rvc_python.__file__).parent)')"
mkdir -p "$SITE/base_model" "$SITE/lib/base_model"
for f in hubert_base.pt rmvpe.pt; do
  ln -sfn "$ROOT/models/rvc/$f" "$SITE/base_model/$f"
  ln -sfn "$ROOT/models/rvc/$f" "$SITE/lib/base_model/$f"
done

[[ -s "$ROOT/models/ocr/PP-OCRv6_det_small.onnx" && -s "$ROOT/models/ocr/PP-OCRv6_rec_small_cyrillic.onnx" ]] \
  || { echo "OCR-модели отсутствуют в models/ocr — переклонируйте репозиторий целиком" >&2; exit 1; }

# ---------- 3. голоса Warcraft III ----------
if [[ "$VOICES" == "all" ]]; then
  log "скачиваю все голоса Warcraft III (~3 ГБ)"
  "$ROOT/.venv/bin/python" "$ROOT/rvc_convert.py" --fetch-all
elif [[ -n "$VOICES" ]]; then
  for v in ${VOICES//,/ }; do
    log "голос: $v"
    "$ROOT/.venv/bin/python" "$ROOT/rvc_convert.py" --fetch "$v" || echo "не вышел голос $v — см. wc3 -l"
  done
fi

log "готово. Проверка: ./tools/wc3 -l  и  ./tools/ozvuch samples/chat_light.png"
