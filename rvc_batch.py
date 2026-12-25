#!/usr/bin/env python3
"""Пакетная RVC-конвертация по jobs.json (модель голоса грузится один раз на голос).

Запускать интерпретатором .venv репозитория:
    python rvc_batch.py jobs.json   # {"jobs":[{"id","voice","pitch","in","out"}]}
"""
import json
import sys
import time
from pathlib import Path
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import rvc_convert  # noqa: E402


def main():
    jobs = json.loads(open(sys.argv[1], encoding="utf-8").read())["jobs"]
    from rvc_python.infer import RVCInference

    # один инстанс: переключение голоса = загрузка новой модели
    rvc = None
    cur = None
    # группируем по голосу, чтобы не перезагружать модель
    order = sorted(range(len(jobs)), key=lambda i: (jobs[i]["voice"], jobs[i]["id"]))
    for n, i in enumerate(order, 1):
        j = jobs[i]
        voice = j["voice"]
        if rvc is None:
            pth, idx = rvc_convert.find_model(voice)
            if not pth:
                rvc_convert.fetch(voice)
                pth, idx = rvc_convert.find_model(voice)
            rvc = RVCInference(device="cpu", model_path=str(pth),
                               index_path=str(idx or ""), version="v2")
            cur = voice
        elif voice != cur:
            pth, idx = rvc_convert.find_model(voice)
            if not pth:
                rvc_convert.fetch(voice)
                pth, idx = rvc_convert.find_model(voice)
            rvc.load_model(str(pth), version="v2", index_path=str(idx or ""))
            cur = voice
        rvc.set_params(f0method="rmvpe", f0up_key=int(j.get("pitch", 0)), index_rate=0.6,
                       filter_radius=3, resample_sr=0, rms_mix_rate=0.25, protect=0.5)
        t0 = time.time()
        Path(j["out"]).parent.mkdir(parents=True, exist_ok=True)
        rvc.infer_file(j["in"], j["out"])
        print(f"rvc {n}/{len(jobs)} ({time.time() - t0:.1f}s) {j['id']} [{voice}]", flush=True)


if __name__ == "__main__":
    main()
