#!/usr/bin/env bash
#
# Nightly backup: MongoDB (the system of record) plus interview media, into a
# timestamped directory with checksums and a retention window.
#
# Required:  MONGO_URL    mongodb://user:pass@host:27017/proofwright?authSource=admin
# Optional:  DB_NAME      default "proofwright" (must match the deployment)
#            MEDIA_DIR    interview recordings; skipped when unset
#            BACKUP_DIR   default /var/backups/proofwright
#            RETENTION_DAYS  default 14
#
# Cron (02:17 UTC daily), mailing any failure to the address in MAILTO:
#   MAILTO=ops@example.com
#   17 2 * * * MONGO_URL=... MEDIA_DIR=/data/proofwright-media \
#       /opt/proofwright/scripts/backup.sh
#
# Restore procedure and the rehearsal checklist: docs/OPERATIONS.md.
set -euo pipefail

: "${MONGO_URL:?MONGO_URL must be set}"

DB_NAME="${DB_NAME:-proofwright}"
MEDIA_DIR="${MEDIA_DIR:-}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/proofwright}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

case "$BACKUP_DIR" in
  ""|"/") echo "[backup] refusing to use BACKUP_DIR=${BACKUP_DIR}" >&2; exit 1 ;;
esac

for tool in mongodump sha256sum; do
  command -v "$tool" >/dev/null 2>&1 || {
    echo "[backup] missing required tool: ${tool}" >&2
    exit 1
  }
done

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="${BACKUP_DIR}/${STAMP}"

# Backups contain CVs and recordings: keep them readable only by their owner.
umask 077
mkdir -p "$DEST"

echo "[backup] mongodump ${DB_NAME} -> ${DEST}/mongo-${DB_NAME}.archive.gz"
mongodump --uri="$MONGO_URL" --db="$DB_NAME" \
  --archive="${DEST}/mongo-${DB_NAME}.archive" --gzip

if [ -n "$MEDIA_DIR" ] && [ -d "$MEDIA_DIR" ]; then
  echo "[backup] rsync ${MEDIA_DIR} -> ${DEST}/media"
  mkdir -p "${DEST}/media"
  rsync -a --delete "${MEDIA_DIR%/}/" "${DEST}/media/"
else
  echo "[backup] MEDIA_DIR unset or missing; skipping interview recordings"
fi

# Checksums prove an archive was not truncated between here and the restore host.
(cd "$DEST" && find . -type f ! -name SHA256SUMS -print0 \
  | sort -z | xargs -0 sha256sum) > "${DEST}/SHA256SUMS"

{
  echo "created_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "host=$(hostname)"
  echo "db_name=${DB_NAME}"
  echo "media_dir=${MEDIA_DIR:-none}"
  echo -n "mongodump="; mongodump --version | head -n1
} > "${DEST}/manifest.txt"

# Retention: remove whole backup directories older than RETENTION_DAYS.
find "$BACKUP_DIR" -mindepth 1 -maxdepth 1 -type d -mtime "+${RETENTION_DAYS}" \
  -print -exec rm -rf {} +

echo "[backup] done: ${DEST} ($(du -sh "$DEST" | cut -f1))"
