#!/usr/bin/env python3
"""Пакетный синтез Silero по jobs.json (модель грузится один раз).

Запускать интерпретатором .venv репозитория:
    python tts_batch.py jobs.json   # {"jobs":[{"id","text","speaker","out"}]}
"""
import json
import re
import sys
import time
from pathlib import Path
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import voice_tts as tts  # noqa: E402


def main():
    jobs = json.loads(open(sys.argv[1], encoding="utf-8").read())["jobs"]
    model = tts.load()
    need_en = any(re.search(r"[A-Za-z]", j["text"]) for j in jobs)
    model_en = tts.load_en() if need_en else None
    for i, j in enumerate(jobs, 1):
        t0 = time.time()
        pcm = tts.synth(model, j["text"], speaker=j.get("speaker", "aidar"), model_en=model_en)
        tts.save_wav(j["out"], pcm, tts.SR)
        print(f"tts {i}/{len(jobs)} {len(pcm) / tts.SR:5.2f}s ({time.time() - t0:.1f}s) {j['id']}",
              flush=True)


if __name__ == "__main__":
    main()
