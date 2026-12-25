#!/usr/bin/env python3
"""ozvuch — озвучка переписки по ролям (скриншоты → OCR, или текст/экспорт).

    ozvuch <папка|файл...> [--voices гр1,гр2] [--pitch N] [--seed N] [--out ПУТЬ]

Изображения (png/jpg/webp) распознаются локальным RapidOCR (ONNX, CPU), роли
определяются по стороне пузыря (слева/справа). Тексты (.txt «Имя: текст»,
Telegram result.json, html-экспорт) разбираются напрямую. Каждому файлу —
свой WAV; голоса: заданные через --voices или два случайных голоса WC3.
"""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import rvc_convert  # noqa: E402
from parsers import IMG_EXT, TXT_EXT, parse_tg_html, parse_tg_json, parse_txt  # noqa: E402

# Один venv на всё: интерпретатор берётся из OZVUCH_PYTHON, иначе текущий (ozvuch сам запущен из .venv)
PY = os.environ.get("OZVUCH_PYTHON", sys.executable)


def ocr_image(path):
    """OCR отдельным процессом: RapidOCR тянет onnxruntime и не грузит torch в основной."""
    p = str(Path(path).resolve())
    out = subprocess.run([PY, str(ROOT / "ocr.py"), "--json", p],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    data = json.loads(out.stdout.strip().splitlines()[-1])
    return data[p]

FEMALE = {"jaina", "maiev", "tyrande", "ladyvashj"}
PAUSE = 0.35  # пауза между репликами, сек
OUT_DIR = ROOT / "out"


# ---------- разбор входных файлов ----------


def load_source(path):
    """Возвращает список сообщений {'speaker','text'} для одного файла."""
    ext = path.suffix.lower()
    if ext in IMG_EXT:
        out = ocr_image(path)
        return [{"speaker": "слева" if m["side"] == "left" else "справа", "text": m["text"]} for m in out]
    if ext in TXT_EXT:
        return parse_txt(path)
    if ext == ".json":
        return parse_tg_json(path)
    if ext in {".html", ".htm"}:
        return parse_tg_html(path)
    return []


def collect(paths):
    """→ [(Path, [msg...]), ...] — по одному пункту на исходный файл."""
    files = []
    for p in paths:
        p = Path(p).expanduser()
        if p.is_dir():
            files += sorted((f for f in p.iterdir() if f.is_file()),
                            key=lambda f: [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", f.name)])
        elif p.is_file():
            files.append(p)
        else:
            sys.exit(f"не найдено: {p}")
    items = []
    for f in files:
        if f.suffix.lower() not in (IMG_EXT | TXT_EXT | {".json", ".html", ".htm"}):
            continue
        msgs = load_source(f)
        if not msgs:
            print(f"[пропуск] {f.name}: текст не найден", file=sys.stderr)
            continue
        items.append((f, msgs))
    return items


# ---------- голоса ----------

def loaded_voices():
    return sorted(k for k in rvc_convert.REG if rvc_convert.find_model(k)[0])


def choose_voices(spec, seed):
    avail = loaded_voices()
    if spec:
        names = [v.strip() for v in re.split(r"[,\s]+", spec) if v.strip()]
        for v in names:
            if v not in rvc_convert.REG:
                sys.exit(f"неизвестный голос: {v}. Список: wc3 -l")
    else:
        if len(avail) < 2:
            sys.exit("нужно хотя бы 2 загруженных голоса (wc3 -d <voice>)")
        rnd = random.Random(seed)
        names = rnd.sample(avail, 2)
    return names


def title(v):
    return f"{rvc_convert.REG[v]['title']} ({v})" if v in rvc_convert.REG else v


# ---------- WAV ----------

def read_wav(path):
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)
    return raw, sr


def write_wav(path, pcm, sr):
    pcm16 = (np.clip(pcm, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm16.tobytes())


# ---------- основной сценарий ----------

def main():
    ap = argparse.ArgumentParser(
        prog="ozvuch",
        description="Озвучка переписки по ролям: скриншоты (OCR) или текст → WAV на каждый файл.",
        epilog="Пример: ozvuch ~/переписка --voices grunt,jaina --pitch 0")
    ap.add_argument("paths", nargs="+", help="папка или файлы (png/jpg/webp, txt, Telegram json/html)")
    ap.add_argument("--voices", "-v", help="голоса через запятую: первый — «слева»/1-й собеседник, второй — «справа»/2-й")
    ap.add_argument("--pitch", type=int, default=0, help="сдвиг тона RVC в полутонах (по умолчанию 0)")
    ap.add_argument("--seed", type=int, default=None, help="зерно случайного выбора голосов")
    ap.add_argument("--out", "-o", help="куда писать WAV (файл или папка; по умолчанию out/ в репозитории)")
    ap.add_argument("--keep-temp", action="store_true", help="не удалять промежуточные файлы")
    a = ap.parse_args()

    t_all = time.time()
    items = collect(a.paths)
    if not items:
        sys.exit("нет подходящих файлов (изображения или текст)")

    # сопоставление ролей и голосов — единое на весь запуск
    voices = choose_voices(a.voices, a.seed)
    mapping, order = {}, []
    for _, msgs in items:
        for m in msgs:
            if m["speaker"] not in mapping:
                mapping[m["speaker"]] = voices[len(order) % len(voices)]
                order.append(m["speaker"])
    print("Голоса: " + ", ".join(f"{sp} → {title(mapping[sp])}" for sp in order))

    work = Path(tempfile.mkdtemp(prefix="ozvuch-"))
    (work / "tts").mkdir()
    (work / "rvc").mkdir()
    tts_jobs, rvc_jobs = [], []
    for it_i, (_, msgs) in enumerate(items):
        for m_i, m in enumerate(msgs):
            jid = f"{it_i:02d}-{m_i:03d}"
            voice = mapping[m["speaker"]]
            tts_jobs.append({"id": jid, "text": m["text"],
                             "speaker": "baya" if voice in FEMALE else "aidar",
                             "out": str(work / "tts" / f"{jid}.wav")})
            rvc_jobs.append({"id": jid, "voice": voice, "pitch": a.pitch,
                             "in": str(work / "tts" / f"{jid}.wav"),
                             "out": str(work / "rvc" / f"{jid}.wav")})
    (work / "jobs.json").write_text(json.dumps({"jobs": rvc_jobs}), encoding="utf-8")
    (work / "tts_jobs.json").write_text(json.dumps({"jobs": tts_jobs}), encoding="utf-8")

    print(f"Синтез: {len(tts_jobs)} реплик")
    subprocess.run([PY, str(ROOT / "tts_batch.py"), str(work / "tts_jobs.json")], check=True)
    print("RVC-конвертация...")
    subprocess.run([PY, str(ROOT / "rvc_batch.py"), str(work / "jobs.json")], check=True)

    # сборка: каждому исходному файлу — свой WAV и расшифровка
    out_arg = Path(a.out).expanduser() if a.out else None
    single = len(items) == 1
    if out_arg and single and out_arg.suffix.lower() == ".wav":
        out_dir, forced_name = out_arg.parent, out_arg.name
    else:
        out_dir = out_arg if out_arg else OUT_DIR
        forced_name = None
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Сборка:")
    for it_i, (src, msgs) in enumerate(items):
        chunks, sr = [], None
        for m_i, m in enumerate(msgs):
            jid = f"{it_i:02d}-{m_i:03d}"
            pcm, sr2 = read_wav(work / "rvc" / f"{jid}.wav")
            sr = sr or sr2
            if chunks:
                chunks.append(np.zeros(int(sr * PAUSE), dtype=np.float32))
            chunks.append(pcm)
        audio = np.concatenate(chunks)
        peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
        if peak > 0.01:
            audio = audio * (0.92 / max(peak, 0.92))
        wav_path = out_dir / (forced_name or (src.stem + ".wav"))
        write_wav(wav_path, audio, sr)
        tr = []
        for m in msgs:
            tr.append(f"[{mapping[m['speaker']]}] {m['text']}")
        wav_path.with_suffix(".txt").write_text("\n".join(tr) + "\n", encoding="utf-8")
        print(f"  {src.name} → {wav_path}  ({len(msgs)} реплик, {len(audio) / sr:.1f} с)")

    if a.keep_temp:
        print("промежуточные файлы:", work)
    else:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Готово за {time.time() - t_all:.1f} с")


if __name__ == "__main__":
    main()
