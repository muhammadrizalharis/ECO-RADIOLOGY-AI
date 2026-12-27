#!/usr/bin/env bash
# Salin basis data tanpa menghentikan aplikasi. Pakai: ./scripts/cadangkan.sh [FOLDER]
set -euo pipefail
cd "$(dirname "$0")/.."

berkas="${1:-cadangan}/eco-$(date +%Y%m%d-%H%M%S).db"
umask 077
mkdir -p "$(dirname "$berkas")"
docker compose exec -T eco python -m app.cli cadangkan >"$berkas.sementara"
mv "$berkas.sementara" "$berkas"
echo "Tersimpan: $berkas ($(du -h "$berkas" | cut -f1))"
