#!/usr/bin/env bash
# Сквозная проверка: текст → Silero → RVC-голос → WAV, затем скриншот → OCR → WAV.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/ozvuch-smoke.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

echo "== 1/3 say: русский + аббревиатуры =="
"$ROOT/tools/say" "Работал с 1С, SQL и API." aidar "$TMP/say.wav" >/dev/null
test -s "$TMP/say.wav"

echo "== 2/3 wc3: синтез + голос Warcraft III =="
VOICE="$(sed -n 's/^\([a-z0-9-]*\) .*загружен$/\1/p' <("$ROOT/tools/wc3" -l) | head -1)"
test -n "$VOICE"
"$ROOT/tools/wc3" -f "$TMP/say.wav" "$VOICE" "$TMP/wc3.wav" >/dev/null 2>&1
test -s "$TMP/wc3.wav"

echo "== 3/3 ozvuch: скриншот → OCR → роли → WAV =="
"$ROOT/tools/ozvuch" "$ROOT/samples/chat_light.png" --seed 1 --out "$TMP/chat.wav" >/dev/null 2>&1
test -s "$TMP/chat.wav"

echo "OK: $(du -h "$TMP"/*.wav | tr '\n' ' ')"
