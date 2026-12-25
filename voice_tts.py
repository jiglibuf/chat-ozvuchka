#!/usr/bin/env python3
"""Offline Silero TTS: text -> wav on CPU, no network needed after model download.

Русский текст идёт через v5_5_ru.pt, английские вставки — через v3_en.pt
(v5_5_ru не знает латиницу и молча её выкидывает, v3_en — наоборот).
Смешанный текст режется по языку на сегменты и склеивается обратно.
"""
import os
import re
import sys
import time
import wave
from pathlib import Path
import compat  # noqa: F401 — UTF-8 в stdout/stderr на Windows

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent
MODEL = str(ROOT / "models" / "silero" / "v5_5_ru.pt")
MODEL_EN = str(ROOT / "models" / "silero" / "v3_en.pt")
SR = 48000

# Голос Silero -> пол, чтобы английские вставки звучали тем же полом
SPEAKER_GENDER = {"aidar": "male", "eugene": "male", "baya": "female",
                  "kseniya": "female", "xenia": "female", "en_2": "male"}
EN_SPEAKER = {"male": "en_2", "female": "en_0"}  # en_2 ~121 Гц, en_0 ~206 Гц

# Насколько придерживать паузу между сегментами разных языков, сек
PAUSE = 0.12

# Свой словарь аббревиатур и брендов, которых нет в ru-normalizr или которые
# он читает неверно. Применяется ДО ru-normalizr, поэтому попадание точное.
# Ключи — в нижнем регистре; цифры/латиница в ключах сохраняются как есть.
LEXICON = {
    "1с": "один эс",
    "1c": "один эс",
    "erp": "е эр пэ",
    "crm": "си ар эм",
    "api": "эй пи ай",
    "json": "джейсон",
    "rest": "рест",
    "b2b": "би ту би",
    "b2c": "би ту си",
    "ит": "и тэ",
    "бд": "бэ дэ",
}
_PREPS = "вск уо"  # предлоги, которые OCR склеивает с цифрой: «с1С», «в1С»

# Как русский человек произносит латинские буквы в аббревиатурах (CRM, QA, SQL).
# Нужно, потому что v3_en глотает аббревиатуры («SQL» = 0.1 с, буквы пропадают).
LATIN_LETTERS = {
    "A": "эй", "B": "би", "C": "си", "D": "ди", "E": "е", "F": "эф",
    "G": "джи", "H": "эйч", "I": "ай", "J": "джей", "K": "кей", "L": "эл",
    "M": "эм", "N": "эн", "O": "о", "P": "пи", "Q": "кью", "R": "ар",
    "S": "эс", "T": "ти", "U": "ю", "V": "ви", "W": "дабл ю", "X": "икс",
    "Y": "уай", "Z": "зэд",
}
_norm = None


def _normalizer():
    """Ленивая инициализация NLP-нормализатора ru-normalizr (TTS-режим).

    enable_latinization=False — латинские слова не переводим в кириллицу,
    их потом отдаёт английской модели split_lang().
    letter_vowel_mode='single' — «ИП» → «и пэ», а не «ии пэ».
    """
    global _norm
    if _norm is None:
        import dataclasses
        from ru_normalizr import NormalizeOptions, Normalizer
        opts = dataclasses.replace(
            NormalizeOptions.tts(),
            enable_latinization=False,
            letter_vowel_mode="single",
            initials_vowel_mode="single",
        )
        _norm = Normalizer(opts)
    return _norm


def _lexicon_tokens(m, spell_latin=True):
    tok = m.group(0)
    low = tok.lower()
    if low in LEXICON:
        return LEXICON[low]
    # OCR-склейка «с1С» / «в1С»: отклеиваем предлог, остаток ищем в словаре
    if len(tok) > 1 and tok[0].lower() in _PREPS and tok[1:].lower() in LEXICON:
        return tok[0] + " " + LEXICON[tok[1:].lower()]
    # «1с8», «1с83» (версии 1С) → «один эс восемь»...
    if low.startswith("1с") or low.startswith("1c"):
        return "один эс " + _normalizer().normalize(tok[2:]).strip()
    # латинская аббревиатура в русском тексте: «SQL» → «эс кью эл»
    if spell_latin and 2 <= len(tok) <= 6 and tok.isascii() and tok.isupper() \
            and tok.isalpha():
        return " ".join(LATIN_LETTERS[ch] for ch in tok)
    return tok


def normalize_text(text):
    """Готовит текст к синтезу: аббревиатуры, числа, даты, единицы.

    Опирается на ru-normalizr (морфологические словари + модели контекста),
    поверх — наш словарь брендов и аббревиатур (LEXICON) и произношение
    латинских аббревиатур по буквам.
    """
    if not text or not text.strip():
        return text
    # целиком английский текст отдаём v3_en как есть, не трогаем
    if not re.search(r"[\u0400-\u04FF]", text):
        return text
    text = re.sub(r"\w+", _lexicon_tokens, text, flags=re.UNICODE)
    try:
        text = _normalizer().normalize(text)
    except Exception:
        pass  # синтез должен работать даже на странном вводе
    return text


# старое имя, на случай внешних вызовов
expand_abbr = normalize_text


def _load(model_path):
    importer = torch.package.PackageImporter(model_path)
    model = importer.load_pickle("tts_models", "model")
    model.to(torch.device("cpu"))
    return model


def load(model_path=MODEL):
    torch.set_num_threads(16)
    return _load(model_path)


def load_en():
    torch.set_num_threads(16)
    return _load(MODEL_EN)


def split_lang(text):
    """Режет текст на куски (lang, text) по алфавиту. Цифры и знаки — к текущему."""
    tokens = re.findall(r"[A-Za-z]+(?:['’\-][A-Za-z]+)*|[\u0400-\u04FF+]+|.", text)
    segs, cur = [], None
    for tok in tokens:
        if re.search(r"[A-Za-z]", tok):
            lang = "en"
        elif re.search(r"[\u0400-\u04FF+]", tok):
            lang = "ru"
        else:
            lang = cur or "ru"
        if segs and segs[-1][0] == lang:
            segs[-1][1] += tok
        else:
            segs.append([lang, tok])
        cur = lang
    out = []
    for lang, chunk in segs:
        chunk = re.sub(r"\s+", " ", chunk).strip()
        if not chunk:
            continue
        # кусок без букв вообще (цифры, пунктуация) — нечего синтезировать
        if not re.search(r"[A-Za-z\u0400-\u04FF]", chunk):
            continue
        out.append((lang, chunk))
    return out


def synth(model, text, speaker="aidar", sr=SR, model_en=None):
    """Синтез с поддержкой смешанного русского и английского текста."""
    text = normalize_text(text)
    segs = split_lang(text)
    if not segs:
        raise ValueError("нет текста для синтеза")
    if len(segs) == 1 and segs[0][0] == "ru":
        return model.apply_tts(text=segs[0][1], speaker=speaker, sample_rate=sr).numpy()

    if any(lang == "en" for lang, _ in segs) and model_en is None:
        model_en = load_en()
    gender = SPEAKER_GENDER.get(speaker, "male")
    en_spk = EN_SPEAKER[gender]

    parts = []
    for i, (lang, chunk) in enumerate(segs):
        if lang == "ru":
            audio = model.apply_tts(text=chunk, speaker=speaker, sample_rate=sr)
        else:
            audio = model_en.apply_tts(text=chunk, speaker=en_spk, sample_rate=sr)
        pcm = audio.numpy().astype(np.float32)
        if parts:
            parts.append(np.zeros(int(sr * PAUSE), dtype=np.float32))
        parts.append(pcm)
    return np.concatenate(parts)


def save_wav(path, pcm, sr):
    pcm16 = (np.clip(pcm, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm16.tobytes())


if __name__ == "__main__":
    text = sys.argv[1] if len(sys.argv) > 1 else "Привет! Проверка локального синтеза речи."
    speaker = sys.argv[2] if len(sys.argv) > 2 else "aidar"
    out = sys.argv[3] if len(sys.argv) > 3 else str(ROOT / "out.wav")
    t0 = time.time()
    model = load()
    print(f"loaded in {time.time() - t0:.1f}s")
    t1 = time.time()
    pcm = synth(model, text, speaker=speaker)
    dt = time.time() - t1
    dur = len(pcm) / float(SR)
    print(f"synth {dur:.2f}s of audio in {dt:.2f}s ({dur / dt:.2f}x realtime), speaker={speaker}")
    save_wav(out, pcm, SR)
    print("wrote", out)
