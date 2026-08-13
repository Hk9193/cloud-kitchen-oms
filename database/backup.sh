#!/usr/bin/env bash
# WHY this runs `docker compose exec postgres pg_dump` instead of a psql
# client on the host: it works identically regardless of whether Postgres
# is exposed on the host at all (the compose file deliberately does NOT
# publish the postgres port to the host — see docker-compose.yml comments)
# and doesn't require pg_dump to be installed on the VPS itself, only inside
# the container that already has it.
set -euo pipefail

cd "$(dirname "$0")/.."

BACKUP_DIR="./database/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
FILENAME="cloud_kitchen_oms_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

# shellcheck disable=SC1091
source .env

echo "Backing up database '${POSTGRES_DB:-cloud_kitchen_oms}'..."

docker compose exec -T postgres pg_dump \
  -U "${POSTGRES_USER:-oms_user}" \
  "${POSTGRES_DB:-cloud_kitchen_oms}" \
  | gzip > "${BACKUP_DIR}/${FILENAME}"

echo "Backup written to ${BACKUP_DIR}/${FILENAME}"

# WHY prune backups older than 30 days automatically: without this, a daily
# cron backup (see README) would silently fill the VPS disk over months,
# eventually crashing the whole app when the disk hits 100%.
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +30 -delete

echo "Pruned backups older than 30 days."
