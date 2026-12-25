#!/usr/bin/env python3
"""say — локальный синтез речи (Silero TTS, CPU): русский v5_5_ru + английский v3_en.

    say "текст" [голос] [файл.wav]
    say -l

Голоса: aidar (м), baya (ж), kseniya (ж), eugene (м), xenia (ж). По умолчанию aidar, out.wav.
"""
import argparse
import subprocess
import sys
from pathlib import Path
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

ROOT = Path(__file__).resolve().parent
VOICES = {
    "aidar": "муж., размеренный",
    "baya": "жен.",
    "kseniya": "жен.",
    "eugene": "муж.",
    "xenia": "жен.",
}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="say", description="Локальный синтез речи (Silero TTS, CPU)")
    ap.add_argument("text", nargs="?", help="текст для озвучки (кириллица → ru, латиница → en)")
    ap.add_argument("voice", nargs="?", default="aidar", help="голос Silero (по умолчанию aidar)")
    ap.add_argument("out", nargs="?", default=str(ROOT / "out.wav"), help="выходной WAV (по умолчанию out.wav)")
    ap.add_argument("-l", "--list", action="store_true", help="список голосов")
    a = ap.parse_args(argv)

    if a.list:
        print("голоса: " + ", ".join(f"{k} ({v})" for k, v in VOICES.items()))
        return 0
    if not a.text:
        ap.print_help()
        return 2
    if a.voice not in VOICES:
        sys.exit(f"неизвестный голос: {a.voice}. Доступно: {', '.join(VOICES)}")
    return subprocess.run([sys.executable, str(ROOT / "voice_tts.py"), a.text, a.voice, a.out]).returncode


if __name__ == "__main__":
    sys.exit(main())
