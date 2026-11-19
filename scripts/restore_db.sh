#!/usr/bin/env bash
# ==============================================================================
# Tanit-Sense Tested Disaster Recovery Restoration Script
# RTO Target: <= 2 hours
# ==============================================================================
set -euo pipefail

if [ -z "${1:-}" ]; then
    echo "Usage: $0 <path-to-backup-file.sql.gz>"
    exit 1
fi

BACKUP_FILE="$1"
CONTAINER_NAME="${PG_CONTAINER:-tanitsense_postgres_prod}"
DB_NAME="${POSTGRES_DB:-tanitsense_db}"
DB_USER="${POSTGRES_USER:-tanitsense_app}"

if [ ! -f "${BACKUP_FILE}" ]; then
    echo "ERROR: Backup file not found: ${BACKUP_FILE}"
    exit 1
fi

echo "[$(date -Is)] WARNING: Restoring database ${DB_NAME} from ${BACKUP_FILE}..."
read -p "Are you sure you want to proceed? Existing data will be overwritten! (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Restoration aborted by operator."
    exit 0
fi

echo "[$(date -Is)] Decompressing and streaming backup to PostgreSQL container..."
gunzip -c "${BACKUP_FILE}" | docker exec -i "${CONTAINER_NAME}" psql -U "${DB_USER}" -d "${DB_NAME}"

echo "[$(date -Is)] Database restore complete. Verifying current schema..."
docker exec -t "${CONTAINER_NAME}" psql -U "${DB_USER}" -d "${DB_NAME}" -c "SELECT count(*) FROM tenants;"

echo "[$(date -Is)] Restoration successfully verified."
