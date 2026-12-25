#!/usr/bin/env python3
"""wc3 — голоса Warcraft III поверх локального Silero TTS.

    wc3 "текст" [голос] [out.wav]      синтез Silero → конвертация в голос героя
    wc3 -l                             список голосов (загружен / —)
    wc3 -d <голос>                     скачать модель героя с Hugging Face
    wc3 -f in.wav <голос> [out.wav]    конвертировать готовый WAV (без TTS)
    wc3 -p <полутонов> ...             сдвинуть тон (плюс — выше, минус — ниже)

По умолчанию голос thrall, результат — out/<голос>.wav в репозитории.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

ROOT = Path(__file__).resolve().parent


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)]).returncode


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="wc3",
        description="Голоса Warcraft III поверх Silero TTS + RVC (CPU)",
        epilog='Примеры: wc3 "За Орду!" thrall out.wav · wc3 -l · wc3 -f in.wav jaina out.wav · wc3 -p 2 "текст" grunt',
    )
    ap.add_argument("-l", "--list", action="store_true", help="список голосов и статус загрузки")
    ap.add_argument("-d", "--download", metavar="VOICE", help="скачать модель голоса с Hugging Face")
    ap.add_argument("-f", "--file", action="store_true", help="конвертировать готовый WAV: wc3 -f in.wav <голос> [out.wav]")
    ap.add_argument("-p", "--pitch", type=int, default=0, help="сдвиг тона в полутонах")
    ap.add_argument("args", nargs="*", help="текст [голос] [out.wav] (или in.wav голос [out.wav] при -f)")
    a = ap.parse_args(argv)
    rest = a.args

    conv = ROOT / "rvc_convert.py"
    if a.list:
        return run(conv, "--list")
    if a.download:
        return run(conv, "--fetch", a.download)
    if a.file:
        if len(rest) < 2:
            ap.error("укажи входной wav и голос: wc3 -f in.wav <голос> [out.wav]")
        inp, voice = rest[0], rest[1]
        out = Path(rest[2]) if len(rest) > 2 else ROOT / "out" / f"{voice}.wav"
        out.parent.mkdir(parents=True, exist_ok=True)
        return run(conv, "--conv", inp, voice, out, "--pitch", a.pitch)
    if not rest:
        ap.print_help()
        return 1

    text = rest[0]
    voice = rest[1] if len(rest) > 1 else "thrall"
    out = Path(rest[2]) if len(rest) > 2 else ROOT / "out" / f"{voice}.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wc3-") as tmp:
        wav = Path(tmp) / "in.wav"
        rc = run(ROOT / "voice_tts.py", text, "aidar", wav)
        if rc != 0:
            return rc
        return run(conv, "--conv", wav, voice, out, "--pitch", a.pitch)


if __name__ == "__main__":
    sys.exit(main())
