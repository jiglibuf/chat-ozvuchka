#!/usr/bin/env bash
# Обёртка для Linux/macOS: см. tools/smoke.py (сквозная проверка say → wc3 → ozvuch).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${OZVUCH_PYTHON:-$ROOT/.venv/bin/python}"
exec "$PY" "$ROOT/tools/smoke.py" "$@"
