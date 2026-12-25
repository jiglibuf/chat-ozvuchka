# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.1.0] — 2026-12-26

### Added

- Windows support: `install.ps1` (venv, CPU torch, prebuilt `fairseq` wheel, models via
  `tools/bootstrap.py`), wrappers `tools\ozvuch.cmd`, `say.cmd`, `wc3.cmd`, `smoke.cmd`.
- Cross-platform Python CLIs `say.py` and `wc3.py` (the `.sh` wrappers now only forward to them).
- `tools/bootstrap.py`: model download with `hf-mirror.com` fallback, linking RVC base models
  into `rvc_python` (symlink on POSIX, copy on Windows) and an empty `rmvpe.onnx` stub so
  inference never downloads 361 MB at runtime.
- `compat.py`: forces UTF-8 stdout/stderr and subprocess pipes (fixes Cyrillic output on Windows).
- CI runs on Ubuntu and Windows for Python 3.10 and 3.14.

### Fixed

- `voices.json` is read as UTF-8 explicitly (Windows default locale would break Cyrillic titles).
- RVC inference is fully offline: no silent `rmvpe.onnx` download on startup.
- `install.ps1` pins `pip==24.0` (pip 24.1+ rejects `omegaconf==2.0.6` metadata pulled in by
  `rvc-python`); `av==17.1.0` and `pyworld==0.3.5` are pinned so Windows installs from wheels
  instead of building `av` from source.

## [1.0.0] — 2026-12-26

### Added

- `ozvuch` CLI: one WAV (and `.txt` transcript) per source — screenshots (OCR), plain text,
  Telegram `result.json` and HTML export.
- Local OCR on RapidOCR + PP-OCRv6 ONNX models (Cyrillic recognition), bubble side →
  speaker role.
- Russian + English speech synthesis on Silero TTS (`v5_5_ru`, `v3_en`), CPU only.
- RVC voice conversion with 25 Warcraft III hero voices from
  `Warlock700/rvc-warcraft-iii-voices`; automatic download with `hf-mirror.com` fallback.
- Text normalization before synthesis: `ru-normalizr` (numbers, dates, initials, `ООО`, `РФ`)
  plus an extendable `LEXICON` (`1С → один эс`, `API → эй пи ай`, `SQL → эс кью эл`) and
  letter-by-letter reading of Latin abbreviations.
- Single-venv setup: `install.sh` creates `.venv`, installs pinned packages, downloads models
  and optional voices; `tools/say`, `tools/wc3`, `tools/ozvuch`, `tools/smoke.sh`.
- Unit tests for source parsers, CI on Python 3.10 and 3.14, architecture diagram,
  dependency documentation.
