#!/usr/bin/env bash
# Jalankan aplikasi tanpa Docker dan muat ulang setiap kali kodenya berubah.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d .venv ]; then
  "${PYTHON:-python3}" -m venv .venv
  .venv/bin/pip install --quiet --requirement requirements-dev.txt
fi
exec .venv/bin/uvicorn app.main:create_app --factory --reload --reload-dir app --port "${PORT:-8000}"
