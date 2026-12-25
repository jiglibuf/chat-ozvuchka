#!/usr/bin/env bash
# Установка окружения chat-ozvuchka на Linux/macOS: .venv, пакеты, модели, голоса.
# (Для Windows — install.ps1 в PowerShell.)
#
#   ./install.sh                     # всё + два голоса (jaina, thrall)
#   ./install.sh --voices thrall,grunt
#   ./install.sh --all-voices        # все 25 голосов Warcraft III (~3 ГБ)
#   ./install.sh --no-voices         # только база, голоса потом: ./tools/wc3 -d <голос>
#   ./install.sh --deps-only         # только venv и pip-пакеты
#
# Нужны: python3.10 (или uv), gcc/g++ для сборки fairseq, ~4 ГБ на диске.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TORCH_INDEX="https://download.pytorch.org/whl/cpu"
VOICES="jaina,thrall"
DEPS_ONLY=0

while (($#)); do
  case "$1" in
    -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --voices) VOICES="$2"; shift 2 ;;
    --all-voices) VOICES="all"; shift ;;
    --no-voices) VOICES="none"; shift ;;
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

# ---------- 2. модели и голоса ----------
log "модели Silero, RVC и голоса ($VOICES)"
"$ROOT/.venv/bin/python" "$ROOT/tools/bootstrap.py" --voices "$VOICES"

log "готово. Проверка: ./tools/wc3 -l  и  ./tools/smoke.sh"
