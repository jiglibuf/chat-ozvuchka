# Contributing

Thanks for taking a look at chat-ozvuchka! Issues and pull requests are welcome.

## Before you start

- For OCR or voice problems, attach the source screenshot (or text), the exact command you
  ran, the `.txt` transcript next to the WAV, and the voice names used.
- Small, focused changes are easier to review than a big bundle of unrelated edits.

## Local checks

Run the same checks as CI before opening a PR:

```sh
python3 -m unittest discover -s tests -t . -v
python3 -m compileall -q ozvuch.py ocr.py voice_tts.py rvc_convert.py tts_batch.py rvc_batch.py parsers.py tools
```

And a full end-to-end pass when models are installed (needs `.venv` + voices):

```sh
./tools/smoke.sh
```

## Coding notes

- **Parsers (`parsers.py`)** — standard library only, so the unit tests stay light. Add a
  unittest for every parsing change.
- **Text normalization (`voice_tts.py`)** — do not hardcode rules for a single abbreviation;
  extend `LEXICON` (brands and mixed abbreviations) or fix the general pipeline
  (`ru-normalizr` options, `LATIN_LETTERS` letter-by-letter fallback). Normalization runs
  before `split_lang()`, so Cyrillic and Latin parts are routed to the right model.
- **OCR (`ocr.py`)** — heuristics that drop UI noise live here; keep them conservative and
  comment every filter with an example of what it removes.
- **Voices (`rvc_convert.py`, `voices.json`)** — voice keys in `voices.json` are referenced by
  `--voices`; keep titles short and human-readable. Downloads must work with the
  `hf-mirror.com` fallback.
- **Paths** — everything is resolved relative to the repository root (`ROOT`), or through
  `OZVUCH_PYTHON` / `OZVUCH_VOICES_DIR` / `HF_ENDPOINT`. No absolute home paths in code.
- **Models** — never commit `models/silero/`, `models/rvc/`, `models/voices/`, `.venv/` or
  `out/`; only OCR ONNX models (22 MB) live in git.
- **Docs** — keep `README.md`, `docs/DEPENDENCIES.md` and `docs/architecture.svg` in sync
  with user-facing behavior.

## Commits

Use short imperative subjects, e.g. `ozvuch: map bubble side to voice` or
`rvc: fall back to hf-mirror on download errors`. One logical change per commit.
