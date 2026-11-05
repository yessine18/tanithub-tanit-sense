#!/usr/bin/env bash
# ==============================================================================
# Tanit-Sense Automated PostgreSQL Backup Script
# RPO Target: <= 24 hours
# ==============================================================================
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/var/backups/tanitsense}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/tanitsense_db_${TIMESTAMP}.sql.gz"
CONTAINER_NAME="${PG_CONTAINER:-tanitsense_postgres_prod}"
DB_NAME="${POSTGRES_DB:-tanitsense_db}"
DB_USER="${POSTGRES_USER:-tanitsense_app}"

mkdir -p "${BACKUP_DIR}"

echo "[$(date -Is)] Starting automated database snapshot for ${DB_NAME}..."

# Execute pg_dump within container, pipe through gzip
docker exec -t "${CONTAINER_NAME}" pg_dump -U "${DB_USER}" -d "${DB_NAME}" --clean --if-exists | gzip > "${BACKUP_FILE}"

echo "[$(date -Is)] Backup successfully written to ${BACKUP_FILE} ($(du -h "${BACKUP_FILE}" | cut -f1))"

# Prune backups older than 30 days
find "${BACKUP_DIR}" -type f -name "tanitsense_db_*.sql.gz" -mtime +30 -delete
echo "[$(date -Is)] Backup pruning complete."
