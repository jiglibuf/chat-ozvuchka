#!/usr/bin/env python3
"""Генерирует синтетический скриншот переписки (Telegram-подобный) для теста OCR."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
_FONTS = [
    ("/usr/share/fonts/google-noto/NotoSans-Regular.ttf", "/usr/share/fonts/google-noto/NotoSans-Bold.ttf"),
    ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
]
FONT, FONT_B = next((a, b) for a, b in _FONTS if Path(a).exists() and Path(b).exists())


def wrap(draw, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def make(out, messages, size=(1080, 1700), theme="light"):
    W, H = size
    if theme == "light":
        bg, head, left_b, right_b, txt, sub = (227, 230, 234), (255, 255, 255), (255, 255, 255), (198, 226, 255), (0, 0, 0), (140, 145, 150)
    else:
        bg, head, left_b, right_b, txt, sub = (23, 30, 38), (33, 42, 52), (43, 52, 62), (118, 84, 196), (255, 255, 255), (140, 150, 160)
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 34)
    fs = ImageFont.truetype(FONT_B, 34)
    ft = ImageFont.truetype(FONT, 22)
    # шапка
    d.rectangle([0, 0, W, 150], fill=head)
    d.polygon([(30, 75), (60, 50), (60, 100)], fill=(90, 150, 250))
    d.text((470, 35), "Дмитрий", font=fs, fill=txt)
    d.text((455, 90), "был(а) недавно", font=ft, fill=sub)
    # пузыри
    y = 190
    pad, fh = 26, 46
    for side, text, tm in messages:
        maxw = 560
        rows = wrap(d, text, f, maxw)
        bw = max(d.textlength(r, font=f) for r in rows) + 2 * pad
        bh = len(rows) * fh + 60
        tw = d.textlength(tm, font=ft)
        if side == "left":
            x0 = 40
            x1 = x0 + bw
            d.rounded_rectangle([x0, y, x1, y + bh], radius=26, fill=left_b)
            tx, txc = x0 + pad, x1 - tw - 18
        else:
            x1 = W - 40
            x0 = x1 - bw
            d.rounded_rectangle([x0, y, x1, y + bh], radius=26, fill=right_b)
            tx, txc = x0 + pad, x1 - tw - 18
        for i, r in enumerate(rows):
            d.text((tx, y + 18 + i * fh), r, font=f, fill=txt)
        d.text((txc, y + bh - 38), tm, font=ft, fill=sub)
        y += bh + 22
    # поле ввода
    d.rounded_rectangle([30, H - 120, W - 150, H - 40], radius=36, fill=head)
    d.text((56, H - 100), "Сообщение", font=f, fill=sub)
    img.save(out)
    return out


if __name__ == "__main__":
    msgs = [
        ("left", "Привет! Ты уже посмотрел вакансию в 1С?", "12:41"),
        ("right", "Да, посмотрел. Там нужен опыт с API и SQL.", "12:42"),
        ("right", "Завтра позвоню рекрутёру в 11:30.", "12:42"),
        ("left", "Отлично, удачи! Напиши, что получилось.", "12:44"),
    ]
    p = ROOT / "samples"
    p.mkdir(exist_ok=True)
    print(make(p / "chat_light.png", msgs, theme="light"))
    print(make(p / "chat_dark.png", msgs, theme="dark"))
