#!/usr/bin/env bash
# Jalankan semua pemeriksaan yang juga dijalankan CI. Pakai sebelum mengirim perubahan.
set -euo pipefail
cd "$(dirname "$0")/.."

python="${PYTHON:-.venv/bin/python}"
[ -x "$python" ] || python=python3

echo "==> Tes, termasuk tabel mutu penanda"
"$python" -m pytest --quiet
echo "==> Dokumentasi API sesuai kode"
"$python" scripts/tulis_api.py --periksa
echo "==> Skrip"
for berkas in scripts/*.sh; do bash -n "$berkas"; done
if command -v node >/dev/null; then
  for berkas in app/static/*.js; do node --input-type=module --check <"$berkas"; done
fi
echo "Semua pemeriksaan lulus."
