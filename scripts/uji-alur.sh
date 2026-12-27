#!/usr/bin/env bash
# Uji alur lewat peramban di container sementara. Data yang sedang dipakai tidak tersentuh.
# Butuh: pip install -r e2e/requirements.txt && playwright install chromium
set -euo pipefail
cd "$(dirname "$0")/.."

export COMPOSE_PROJECT_NAME=eco-etalase-uji PORT="${PORT_UJI:-18830}"
export ALAMAT="http://localhost:$PORT" SANDI
trap 'docker compose down --volumes --rmi local --timeout 2 >/dev/null 2>&1' EXIT

docker compose up --build --detach --wait
SANDI="$(docker compose exec -T eco python - <contoh/isi_demo.py | sed -n 's/^Kata sandi semuanya: //p')"
python3 -m pytest e2e "$@"
