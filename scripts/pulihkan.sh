#!/usr/bin/env bash
# Ganti basis data dengan sebuah cadangan. Data sekarang dicadangkan lebih dulu.
# Pakai: ./scripts/pulihkan.sh cadangan/eco-....db
set -euo pipefail
cd "$(dirname "$0")/.."

berkas="${1:?Tulis berkas cadangannya}"
read -rp "Semua data sekarang akan diganti dengan $berkas. Lanjutkan? (ya/tidak) " jawab
[ "$jawab" = ya ] || exit 1
./scripts/cadangkan.sh
docker compose stop eco
trap 'docker compose start eco' EXIT
docker compose run --rm --no-deps -T eco python -m app.cli pulihkan <"$berkas"
echo "Selesai. Semua orang perlu masuk lagi."
