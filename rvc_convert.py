#!/usr/bin/env python3
"""RVC-конвертация голоса (Warcraft III).

    rvc_convert.py --list              список голосов и статус загрузки
    rvc_convert.py --fetch <voice>     скачать модель с Hugging Face
    rvc_convert.py --conv <in.wav> <voice> <out.wav> [--pitch 0]

Модели: models/voices/<repo>/*.pth + *.index
Источник: https://huggingface.co/collections/Warlock700/rvc-warcraft-iii-voices
"""
import argparse
import json
import os
import sys
import zipfile
from pathlib import Path
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

ROOT = Path(__file__).resolve().parent
REG = json.loads((ROOT / "voices.json").read_text(encoding="utf-8"))
MODELS_DIR = Path(os.environ.get("OZVUCH_VOICES_DIR", ROOT / "models" / "voices"))


def find_model(voice):
    d = MODELS_DIR / REG[voice]["repo"]
    pths = sorted(d.rglob("*.pth"))
    idxs = sorted(d.rglob("*.index"))
    if not pths:
        return None, None
    return pths[0], (idxs[0] if idxs else None)


def fetch(voice, endpoints=None):
    import requests
    info = REG[voice]
    dest = MODELS_DIR / info["repo"]
    if find_model(voice)[0]:
        print(f"уже загружен: {voice}")
        return
    dest.mkdir(parents=True, exist_ok=True)
    zpath = dest / info["zip"]
    eps = endpoints or [os.environ.get("HF_ENDPOINT", "https://huggingface.co"), "https://hf-mirror.com"]
    last = None
    for ep in eps:
        url = f"{ep.rstrip('/')}/Warlock700/{info['repo']}/resolve/main/{info['zip']}"
        print(f"скачиваю {info['title']} ({info['zip']}) с {ep}...")
        try:
            with requests.get(url, stream=True, timeout=600) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0))
                done = 0
                with open(zpath, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        done += len(chunk)
                        if total:
                            print(f"\r  {done/1e6:.0f}/{total/1e6:.0f} МБ", end="", flush=True)
            print()
            break
        except Exception as e:  # noqa: BLE001 — пробуем следующее зеркало
            last = e
            print(f"\n  не вышло: {e}")
            zpath.unlink(missing_ok=True)
    else:
        raise SystemExit(f"не удалось скачать {voice}: {last}")
    with zipfile.ZipFile(zpath) as z:
        z.extractall(dest)
    zpath.unlink()
    pth, idx = find_model(voice)
    print(f"готово: {pth} | index={'да' if idx else 'нет'}")


def do_list():
    for k, v in sorted(REG.items(), key=lambda kv: kv[1]["title"].lower()):
        st = "загружен" if find_model(k)[0] else "—"
        print(f"{k:<16} {v['title']:<38} {st}")


def convert(inp, voice, out, pitch=0, index_rate=0.6, protect=0.5, rms_mix_rate=0.25, method="rmvpe"):
    from rvc_python.infer import RVCInference
    pth, idx = find_model(voice)
    if not pth:
        print(f"модель '{voice}' не загружена — скачиваю автоматически...", file=sys.stderr)
        fetch(voice)
        pth, idx = find_model(voice)
        if not pth:
            sys.exit(f"не удалось загрузить голос '{voice}'")
    rvc = RVCInference(device="cpu", model_path=str(pth), index_path=str(idx or ""), version="v2")
    rvc.set_params(f0method=method, f0up_key=int(pitch), index_rate=index_rate,
                   filter_radius=3, resample_sr=0, rms_mix_rate=rms_mix_rate, protect=protect)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rvc.infer_file(str(inp), str(out))
    print(f"сохранено: {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--fetch")
    ap.add_argument("--fetch-all", action="store_true")
    ap.add_argument("--conv", nargs=3, metavar=("IN", "VOICE", "OUT"))
    ap.add_argument("--pitch", type=int, default=0)
    ap.add_argument("--index-rate", type=float, default=0.6)
    ap.add_argument("--protect", type=float, default=0.5)
    ap.add_argument("--rms-mix", type=float, default=0.25)
    ap.add_argument("--method", default="rmvpe", choices=["rmvpe", "harvest", "crepe", "pm"])
    a = ap.parse_args()
    if a.list:
        do_list()
    elif a.fetch:
        if a.fetch not in REG:
            sys.exit(f"неизвестный голос: {a.fetch}. Список: wc3 -l")
        fetch(a.fetch)
    elif a.fetch_all:
        for voice in sorted(REG):
            try:
                fetch(voice)
            except SystemExit as e:
                print(f"пропуск {voice}: {e}", file=sys.stderr)
    elif a.conv:
        inp, voice, out = a.conv
        if voice not in REG:
            sys.exit(f"неизвестный голос: {voice}. Список: wc3 -l")
        convert(inp, voice, out, a.pitch, a.index_rate, a.protect, a.rms_mix, a.method)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
