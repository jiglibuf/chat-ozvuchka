#!/usr/bin/env python3
"""OCR скриншотов переписки → сообщения с ролями (слева/справа).

Движок: RapidOCR v3 (ONNX, CPU): детектор PP-OCRv6_det_small + распознаватель
PP-OCRv6_small_rec_cyrillic (метрика-лабс, кириллица+латиница). Модели лежат
в models/ocr. Запускать этим интерпретатором:

    .venv/bin/python ocr.py [--debug] [--json] файлы...

Шаги: боксы RapidOCR → строки (склейка боксов на одной высоте) → чистка
UI-шума (таймстемпы, галочки, имя-лэйбл над пузырём вроде «hh.kz», кнопки
быстрых ответов, поле «Сообщение») → склейка строк в сообщения → сторона по
горизонтальному отступу.
"""
import json
import re
import sys
from pathlib import Path
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

import numpy as np
from PIL import Image
from rapidocr import RapidOCR

ROOT = Path(__file__).resolve().parent
DET_MODEL = ROOT / "models" / "ocr" / "PP-OCRv6_det_small.onnx"
REC_MODEL = ROOT / "models" / "ocr" / "PP-OCRv6_rec_small_cyrillic.onnx"

UI_WORDS = {
    "введите сообщение", "введите сообщение…", "введите сообщение...",
    "напишите сообщение", "message", "сообщение", "сегодня", "вчера",
    "онлайн", "печатает", "печатает…", "был в сети недавно",
    "была в сети недавно", "был в сети только что", "ответить", "переслать",
    "копировать", "изменить", "удалить", "нажмите для продолжения",
}
TIME_RE = re.compile(r"^\[?\d{1,2}[:.]\d{2}\]?$")
DATE_RE = re.compile(r"^\[?\d{1,2}[./]\d{1,2}([./]\d{2,4})?\]?$")
CHECK_RE = re.compile(r"^[√✓✔NVvИ/\\|]+$")
LABEL_RE = re.compile(r"^[A-Za-z0-9_@][A-Za-z0-9._@-]{1,24}$")
HAS_ALNUM = re.compile(r"[0-9A-Za-zА-Яа-яЁё]")
MIN_SCORE = 0.62

_OCR = None


def _engine():
    global _OCR
    if _OCR is None:
        _OCR = RapidOCR(params={
            "Global.model_root_dir": str(ROOT / "models"),
            "Det.model_path": str(DET_MODEL),
            "Rec.model_path": str(REC_MODEL),
            "Rec.rec_img_shape": [3, 48, 640],
            "Global.use_cls": False,
        })
    return _OCR


def _clean(t):
    return re.sub(r"\s+", " ", t).strip()


def _is_ui(text):
    t = _clean(text).lower().strip(".,!…\"'()«»[]")
    t = t.lstrip("+-—•· ").strip()
    if t in UI_WORDS:
        return True
    return any(t.startswith(p) for p in (
        "введите сообщ", "напишите сообщ", "сообщение", "был в сети", "была в сети",
        "был(а)", "была(", "был(", "печатает", "онлайн"))


def _strip_tail(text):
    """Убирает с конца строки время и галочки прочтения («14:50 N»)."""
    parts = _clean(text).split(" ")
    while len(parts) > 1 and (TIME_RE.match(parts[-1]) or (len(parts[-1]) <= 3 and CHECK_RE.match(parts[-1]))):
        parts.pop()
    return " ".join(parts)


def _boxes(path):
    """Сырые боксы RapidOCR → список словарей."""
    res = _engine()(str(path))
    out = []
    boxes = [] if res.boxes is None else res.boxes
    txts = [] if res.txts is None else res.txts
    scores = [] if res.scores is None else res.scores
    for box, txt, sc in zip(boxes, txts, scores):
        t = _clean(txt)
        if not t or float(sc) < MIN_SCORE or not HAS_ALNUM.search(t):
            continue
        xs = [float(p[0]) for p in box]
        ys = [float(p[1]) for p in box]
        out.append({"text": t, "score": float(sc), "x0": min(xs), "x1": max(xs),
                    "y0": min(ys), "y1": max(ys)})
    return out


def _lines(boxes):
    """Склейка боксов на одной высоте в строки (слева направо)."""
    lines = []
    for b in sorted(boxes, key=lambda r: (r["y0"], r["x0"])):
        h = b["y1"] - b["y0"]
        host = None
        for l in lines:
            ov = min(l["y1"], b["y1"]) - max(l["y0"], b["y0"])
            if ov > 0.5 * min(h, l["y1"] - l["y0"]):
                host = l
                break
        if host is None:
            lines.append({**b, "parts": [b]})
        else:
            host["parts"].append(b)
            host["x0"] = min(host["x0"], b["x0"])
            host["x1"] = max(host["x1"], b["x1"])
            host["y0"] = min(host["y0"], b["y0"])
            host["y1"] = max(host["y1"], b["y1"])
    for l in lines:
        l["parts"].sort(key=lambda r: r["x0"])
        l["text"] = _clean(" ".join(p["text"] for p in l["parts"]))
        l["score"] = sum(p["score"] for p in l["parts"]) / len(l["parts"])
    lines.sort(key=lambda l: (l["y0"], l["x0"]))
    return lines


def _is_label(t):
    return bool(LABEL_RE.match(t)) and ("." in t or "@" in t or t.islower())


def _drop_buttons(lines):
    """Убирает ряды кнопок быстрого ответа («да» «нет» на одной высоте)."""
    if len(lines) < 3:
        return lines
    med_h = float(np.median([l["y1"] - l["y0"] for l in lines]))
    drop = set()
    by_band = {}
    for i, l in enumerate(lines):
        by_band.setdefault(round((l["y0"] + l["y1"]) / 2 / max(med_h * 0.8, 1)), []).append(i)
    for idxs in by_band.values():
        if len(idxs) < 2:
            continue
        grp = [lines[i] for i in idxs]
        if all(len(l["text"]) <= 22 and not l["text"].endswith((".", "!", "?", "…")) for l in grp):
            drop.update(idxs)
    return [l for i, l in enumerate(lines) if i not in drop]


def ocr_image(path, debug=False):
    """Возвращает [{'side': 'left'|'right', 'text': str, 'y': float}, ...]."""
    img = Image.open(path)
    W, _H = img.size
    lines = _lines(_boxes(path))
    if debug:
        for l in lines:
            print(f"  [row {l['score']:.2f}] ({l['x0']:.0f}-{l['x1']:.0f},{l['y0']:.0f}) {l['text']}")

    kept = []
    for l in lines:
        if _is_ui(l["text"]) or _is_label(l["text"]):
            continue
        l["text"] = _strip_tail(l["text"])
        if not l["text"] or TIME_RE.match(l["text"]) or DATE_RE.match(l["text"]) or _is_ui(l["text"]):
            continue
        kept.append(l)
    kept = _drop_buttons(kept)
    if not kept:
        return []

    med_h = float(np.median([l["y1"] - l["y0"] for l in kept]))

    # кнопки инлайн-клавиатуры одной строкой («да нет»): короткие слова,
    # без знаков, после пузыря на заметном отступе
    def _keyboard_like(i, l):
        words = l["text"].split(" ")
        if len(words) < 2 or len(words) > 3 or any(len(w) > 6 for w in words):
            return False
        if l["text"] != l["text"].lower() or l["text"].endswith((".", "!", "?", "…", ",")):
            return False
        return i > 0 and (l["y0"] - kept[i - 1]["y1"]) > 1.3 * med_h

    kept = [l for i, l in enumerate(kept) if not _keyboard_like(i, l)]
    if not kept:
        return []

    # имя собеседника в шапке чата: короткая строка без знаков в самом верху
    H = img.size[1]
    kept = [l for i, l in enumerate(kept)
            if not (l["y1"] < 0.10 * H and len(l["text"]) <= 22
                    and (l["x1"] - l["x0"]) < 0.5 * W
                    and not l["text"].endswith((".", "!", "?", ",", "…"))
                    and (i + 1 >= len(kept) or (kept[i + 1]["y0"] - l["y1"]) > 1.2 * med_h))]
    if not kept:
        return []

    def side_of(x0, x1):
        return "right" if (W - x1) < x0 else "left"

    msgs = []
    for l in kept:
        sd = side_of(l["x0"], l["x1"])
        if msgs and msgs[-1]["side"] == sd and (l["y0"] - msgs[-1]["y1"]) < 0.9 * med_h:
            m = msgs[-1]
            m["text"] = _clean(m["text"] + " " + l["text"])
            m["x0"] = min(m["x0"], l["x0"])
            m["x1"] = max(m["x1"], l["x1"])
            m["y1"] = max(m["y1"], l["y1"])
        else:
            msgs.append({"side": sd, "text": l["text"], "x0": l["x0"], "x1": l["x1"],
                         "y0": l["y0"], "y1": l["y1"]})
    for m in msgs:
        m["side"] = side_of(m["x0"], m["x1"])
    return [{"side": m["side"], "text": m["text"], "y": m["y0"]} for m in msgs]


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--json" in sys.argv:
        print(json.dumps({a: ocr_image(a) for a in args}, ensure_ascii=False))
    else:
        for p in args:
            print(f"=== {p} ===")
            for m in ocr_image(p, debug="--debug" in sys.argv):
                print(f"[{m['side']:5}] {m['text']}")
