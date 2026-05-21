#!/bin/bash
# scripts/backup_db.sh — Task 3.9: Database backup script
# Cron: 0 2 * * * /path/to/backup_db.sh
#
# Usage:
#   ./scripts/backup_db.sh              # backup mặc định (env từ .env)
#   BACKUP_DIR=/custom/path ./scripts/backup_db.sh

set -euo pipefail

# Load .env nếu có
ENV_FILE="$(dirname "$0")/../backend-v2/.env"
if [ -f "$ENV_FILE" ]; then
    export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-pacs_db}"
DB_USER="${DB_USER:-pacs_user}"
BACKUP_DIR="${BACKUP_DIR:-$(dirname "$0")/../backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

mkdir -p "$BACKUP_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
FILENAME="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz"

echo "[Backup] Starting backup: ${DB_NAME} → ${FILENAME}"

# pg_dump + gzip
PGPASSWORD="${DB_PASS}" pg_dump \
    -h "$DB_HOST" \
    -p "$DB_PORT" \
    -U "$DB_USER" \
    -d "$DB_NAME" \
    --no-owner \
    --no-privileges \
    --if-exists \
    --clean \
    | gzip > "$FILENAME"

SIZE=$(du -sh "$FILENAME" | cut -f1)
echo "[Backup] Done: ${FILENAME} (${SIZE})"

# Xóa backup cũ hơn RETENTION_DAYS ngày
DELETED=$(find "$BACKUP_DIR" -name "${DB_NAME}_*.sql.gz" -mtime +${RETENTION_DAYS} -delete -print | wc -l)
echo "[Backup] Cleaned ${DELETED} old backup(s) (> ${RETENTION_DAYS} days)"
