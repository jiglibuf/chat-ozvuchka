# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
