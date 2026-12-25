"""Разбор текстовых источников переписки: .txt/.md, Telegram result.json, HTML-экспорт.

Только стандартная библиотека — модуль тестируется без тяжёлых зависимостей.
"""
import json
import re
from pathlib import Path

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
TXT_EXT = {".txt", ".md"}


def parse_txt(path):
    """Текст: строки «Имя: текст» → роли; иначе один говорящий."""
    lines = [l.strip() for l in Path(path).read_text(encoding="utf-8", errors="replace").splitlines()]
    lines = [l for l in lines if l]
    named = re.compile(r"^([A-Za-zА-Яа-яЁё][\w \-.'’]{0,30}?)\s*[:—]\s*(.+)$")
    hits = [named.match(l) for l in lines]
    if lines and sum(1 for h in hits if h) >= max(1, len(lines) // 2):
        msgs = []
        for l, h in zip(lines, hits):
            if h:
                msgs.append({"speaker": h.group(1).strip(), "text": h.group(2).strip()})
            elif msgs:
                msgs[-1]["text"] += " " + l
        return msgs
    return [{"speaker": "говорящий", "text": l} for l in lines]


def _tg_text(val):
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        return "".join(p if isinstance(p, str) else p.get("text", "") for p in val)
    return ""


def parse_tg_json(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    msgs = []
    if isinstance(data, dict) and "messages" in data:
        items = data["messages"]
    elif isinstance(data, dict) and "chats" in data:
        items = [m for c in data["chats"].get("list", []) for m in c.get("messages", [])]
    else:
        items = data if isinstance(data, list) else []
    for m in items:
        if not isinstance(m, dict):
            continue
        text = _tg_text(m.get("text")).strip()
        if m.get("type", "message") != "message" or not text:
            continue
        msgs.append({"speaker": str(m.get("from") or "говорящий"), "text": text})
    return msgs


def parse_tg_html(path):
    html = Path(path).read_text(encoding="utf-8", errors="replace")
    msgs = []
    for m in re.finditer(r'class="from_name"[^>]*>\s*(.*?)\s*</div>|class="text">(.*?)</div>', html, re.S):
        if m.group(1) is not None:
            cur = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        elif m.group(2) is not None and "cur" in locals():
            txt = re.sub(r"<br\s*/?>", " ", m.group(2))
            txt = re.sub(r"<[^>]+>", "", txt)
            txt = re.sub(r"\s+", " ", txt).strip()
            if txt:
                msgs.append({"speaker": cur, "text": txt})
    return msgs
