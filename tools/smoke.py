#!/usr/bin/env python3
"""Сквозная проверка: текст → Silero → RVC-голос → WAV, затем скриншот → OCR → WAV.

    python tools/smoke.py    (или ./tools/smoke.sh, tools\\smoke.cmd)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows


def run(*args, capture=False):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=capture, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        if capture:
            print(r.stdout)
            print(r.stderr, file=sys.stderr)
        sys.exit(f"шаг завершился с кодом {r.returncode}: {' '.join(map(str, args))}")
    return r.stdout if capture else ""


def main():
    with tempfile.TemporaryDirectory(prefix="ozvuch-smoke-") as tmp:
        tmp = Path(tmp)

        print("== 1/3 say: русский + аббревиатуры ==")
        run(ROOT / "say.py", "Работал с 1С, SQL и API.", "aidar", tmp / "say.wav")
        assert (tmp / "say.wav").stat().st_size > 0

        print("== 2/3 wc3: синтез + голос Warcraft III ==")
        listing = run(ROOT / "wc3.py", "-l", capture=True)
        voice = next((line.split()[0] for line in listing.splitlines() if "загружен" in line), "")
        if not voice:
            sys.exit("нет ни одного загруженного голоса: python tools/bootstrap.py --voices jaina,thrall")
        run(ROOT / "wc3.py", "-f", tmp / "say.wav", voice, tmp / "wc3.wav")
        assert (tmp / "wc3.wav").stat().st_size > 0

        print("== 3/3 ozvuch: скриншот → OCR → роли → WAV ==")
        run(ROOT / "ozvuch.py", ROOT / "samples" / "chat_light.png", "--seed", "1", "--out", tmp / "chat.wav")
        assert (tmp / "chat.wav").stat().st_size > 0

        sizes = ", ".join(f"{p.name} {p.stat().st_size // 1024} КБ" for p in sorted(tmp.glob("*.wav")))
        print(f"OK: {sizes}")


if __name__ == "__main__":
    main()
