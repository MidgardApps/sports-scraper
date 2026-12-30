#!/bin/sh
# Enter marked secrets in the local stack, and collect what the server kept (APP-LOG-001). The hosted job
# secret-leak then searches the database and the logs of every service, and scripts/check-ci-local.sh does
# the same. The stack stays up. leak-data/ is ignored by git.
set -eu

ROOT="$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export POSTGRES_USER="${POSTGRES_USER:-sports}" POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-sports-e2e-only}"
export POSTGRES_DB="${POSTGRES_DB:-sports}" SCHEDULE_ENABLED=false
# Made up for this run, so the key of a model can be stored.
SETTINGS_KEY="$(python3 -c 'import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
export SETTINGS_KEY

docker compose up --wait --build --quiet-pull
rm -rf leak-data
mkdir -p leak-data/sources
python3 scripts/leak-visit.py "http://127.0.0.1:${WEB_PORT:-5173}" leak-data/markers.env
docker compose exec -T postgres pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" >leak-data/sources/database.sql
docker compose logs --no-color >leak-data/sources/logs.txt
