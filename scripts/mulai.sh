#!/usr/bin/env bash
# Bangun dan jalankan dengan Docker, lalu buat admin pertama. Pakai: ./scripts/mulai.sh [NAMA_PENGGUNA_ADMIN]
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose up --build --detach --wait
echo "Siap di http://localhost:${PORT:-8000}"
if [ $# -gt 0 ]; then
  docker compose exec eco python -m app.cli buat-admin "$1" "$1"
else
  echo "Buat admin: ./scripts/mulai.sh NAMA_PENGGUNA"
fi
