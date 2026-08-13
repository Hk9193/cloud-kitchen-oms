#!/usr/bin/env bash
# WHY this DROPS and recreates the schema before restoring instead of
# restoring on top of the existing data: pg_dump's plain-SQL output can
# fail with "relation already exists" errors on a non-empty database.
# Requiring an explicit typed confirmation below prevents this destructive
# step from ever running by accident.
set -euo pipefail

cd "$(dirname "$0")/.."

if [ $# -ne 1 ]; then
  echo "Usage: $0 <path-to-backup.sql.gz>"
  exit 1
fi

BACKUP_FILE="$1"
if [ ! -f "$BACKUP_FILE" ]; then
  echo "Backup file not found: $BACKUP_FILE"
  exit 1
fi

# shellcheck disable=SC1091
source .env

echo "WARNING: this will PERMANENTLY ERASE the current database"
echo "         '${POSTGRES_DB:-cloud_kitchen_oms}' and replace it with the"
echo "         contents of: $BACKUP_FILE"
read -r -p "Type the database name to confirm: " CONFIRM
if [ "$CONFIRM" != "${POSTGRES_DB:-cloud_kitchen_oms}" ]; then
  echo "Confirmation did not match. Aborting — nothing was changed."
  exit 1
fi

echo "Dropping and recreating schema..."
docker compose exec -T postgres psql -U "${POSTGRES_USER:-oms_user}" -d "${POSTGRES_DB:-cloud_kitchen_oms}" \
  -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"

echo "Restoring from ${BACKUP_FILE}..."
gunzip -c "$BACKUP_FILE" | docker compose exec -T postgres psql -U "${POSTGRES_USER:-oms_user}" -d "${POSTGRES_DB:-cloud_kitchen_oms}"

echo "Restore complete."
