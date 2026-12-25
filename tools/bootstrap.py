#!/usr/bin/env python3
"""Скачивание моделей и подключение служебных файлов RVC (Linux · Windows).

    python tools/bootstrap.py [--voices jaina,thrall|all|none]

Делает три вещи:
  1. модели Silero TTS  → models/silero/  (v5_5_ru.pt, v3_en.pt)
  2. служебные RVC      → models/rvc/     (hubert_base.pt, rmvpe.pt) и подключает их к пакету
     rvc_python: симлинком на Linux/macOS, копией на Windows
  3. голоса героев      → models/voices/  (через rvc_convert.py --fetch)

Уже лежащие файлы пропускаются. Зеркало Hugging Face: HF_ENDPOINT (фолбэк hf-mirror.com).
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

SILERO = {
    "v5_5_ru.pt": "https://models.silero.ai/models/tts/ru/v5_5_ru.pt",
    "v3_en.pt": "https://models.silero.ai/models/tts/en/v3_en.pt",
}
RVC_BASE = ["hubert_base.pt", "rmvpe.pt"]  # Daswer123/RVC_Base на Hugging Face
OCR_REQUIRED = ["models/ocr/PP-OCRv6_det_small.onnx", "models/ocr/PP-OCRv6_rec_small_cyrillic.onnx"]


def log(msg):
    print(f"==> {msg}", flush=True)


def download(url, dest, retries=5):
    import time

    import requests

    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        log(f"уже есть: {dest.relative_to(ROOT)}")
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=(30, 180)) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0))
                done = 0
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        done += len(chunk)
                        if total:
                            print(f"\r  {dest.name}: {done/1e6:.0f}/{total/1e6:.0f} МБ", end="", flush=True)
            print()
            if total and done != total:
                raise IOError(f"скачано {done} из {total} байт")
            tmp.replace(dest)
            return True
        except Exception as e:  # noqa: BLE001 — сеть бывает рваной, пробуем ещё раз
            print(f"\n  не вышло ({attempt}/{retries}): {e}")
            tmp.unlink(missing_ok=True)
            if attempt < retries:
                time.sleep(2 * attempt)
    return False


def fetch_hf(rel, dest):
    """Скачать файл из HF c фолбэком на hf-mirror.com."""
    endpoints = [os.environ.get("HF_ENDPOINT", "https://huggingface.co"), "https://hf-mirror.com"]
    seen = set()
    for ep in endpoints:
        ep = ep.rstrip("/")
        if ep in seen:
            continue
        seen.add(ep)
        if download(f"{ep}/{rel}", dest):
            return True
    return False


def link_rvc_models():
    """Подключить models/rvc/* к пакету rvc_python (он ищет их у себя в base_model/)."""
    import rvc_python

    site = Path(rvc_python.__file__).resolve().parent
    for sub in ("base_model", "lib/base_model"):
        target_dir = site / sub
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in RVC_BASE:
            src = ROOT / "models" / "rvc" / name
            dst = target_dir / name
            if not src.exists():
                continue
            if dst.exists() or dst.is_symlink():
                try:
                    if dst.exists() and dst.samefile(src):
                        continue
                except OSError:
                    pass
                dst.unlink()
            try:
                os.symlink(src, dst)
            except (OSError, NotImplementedError):
                shutil.copy2(src, dst)

    # rvc_python при каждом старте качает rmvpe.onnx (361 МБ), если файла нет в base_model/,
    # хотя при f0method=rmvpe ONNX не используется (F0 считает rmvpe.pt). Кладём заглушку,
    # чтобы инференс оставался офлайновым.
    onnx_stub = site / "base_model" / "rmvpe.onnx"
    if not onnx_stub.exists():
        onnx_stub.write_bytes(b"")
    log("служебные модели RVC подключены к rvc_python")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Модели и голоса chat-ozvuchka")
    ap.add_argument("--voices", default="", help="голоса через запятую, или all, или none")
    ap.add_argument("--skip-rvc-link", action="store_true", help="не трогать пакет rvc_python")
    a = ap.parse_args(argv)

    log("модели Silero TTS")
    for name, url in SILERO.items():
        if not download(url, ROOT / "models" / "silero" / name):
            sys.exit(f"не удалось скачать {name}: проверьте сеть до models.silero.ai")

    log("служебные модели RVC (hubert_base, rmvpe)")
    for name in RVC_BASE:
        dest = ROOT / "models" / "rvc" / name
        if not fetch_hf(f"Daswer123/RVC_Base/resolve/main/{name}", dest):
            sys.exit(f"не удалось скачать {name} ни с huggingface.co, ни с hf-mirror.com")

    missing = [p for p in OCR_REQUIRED if not (ROOT / p).exists()]
    if missing:
        sys.exit(f"в репозитории нет OCR-моделей: {', '.join(missing)} — переклонируйте репозиторий целиком")

    if not a.skip_rvc_link:
        link_rvc_models()

    voices = a.voices.strip()
    if voices and voices.lower() not in ("none", "no"):
        import rvc_convert

        keys = sorted(rvc_convert.REG) if voices == "all" else [v.strip() for v in voices.split(",") if v.strip()]
        for v in keys:
            if v not in rvc_convert.REG:
                print(f"пропуск: неизвестный голос {v}", file=sys.stderr)
                continue
            log(f"голос: {v}")
            try:
                rvc_convert.fetch(v)
            except SystemExit as e:
                print(f"  не вышел {v}: {e}", file=sys.stderr)
    log("готово")


if __name__ == "__main__":
    main()
