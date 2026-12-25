#!/usr/bin/env bash
# CapTrader SQLite backup wrapper.
# Triggered by deployment/captrader-backup.timer (daily).
# Uses the Python stdlib sqlite3 Online Backup API (Connection.backup())
# rather than the sqlite3 CLI, so it has zero system-level dependencies
# beyond the venv that the bot itself already requires. CH-004 mitigation.
#
# Behaviour:
#   1. Snapshot $REPO_ROOT/captrader.db to $BACKUP_DIR/captrader-YYYYMMDD.db
#      Same calendar day's run overwrites — one backup per day, retention via mtime.
#   2. Prune $BACKUP_DIR/captrader-*.db older than $RETENTION_DAYS (default 30).
#
# CH-035: $BACKUP_DIR defaults OFF-TREE. It was $REPO_ROOT/backups, which put
# 123 MB of backups one directory above the database they protect — so any
# accident that removed the working tree (rm -rf, `git clean -xfd`, a bad
# worktree cleanup) took the database AND every backup of it in one step.
# CH-032 condition 6 designates captrader.db "the sole record of the
# experiment"; a backup inside the thing it protects is not a backup.
#
# Override with CAPTRADER_BACKUP_DIR to place backups on a different physical
# disk (see deployment/captrader-backup.service).
#
# Exit codes: 0 ok; non-zero -> systemd journals the failure on the *.service unit.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB_PATH="$REPO_ROOT/captrader.db"
BACKUP_DIR="${CAPTRADER_BACKUP_DIR:-$HOME/.local/share/captrader/backups}"
PY="$REPO_ROOT/venv/bin/python"
RETENTION_DAYS="${CAPTRADER_BACKUP_RETENTION_DAYS:-30}"

if [[ ! -x "$PY" ]]; then
    echo "ERROR: $PY not executable. Run ./setup.sh first." >&2
    exit 2
fi

if [[ ! -f "$DB_PATH" ]]; then
    echo "ERROR: $DB_PATH not found. Run ./setup.sh first." >&2
    exit 3
fi

# Fail closed if the destination is inside the working tree — the whole point
# of CH-035 is that it must not be, and a well-meaning override could undo it.
case "$(readlink -m "$BACKUP_DIR")/" in
    "$REPO_ROOT"/*)
        echo "ERROR: CAPTRADER_BACKUP_DIR ($BACKUP_DIR) is inside the working tree." >&2
        echo "       Backups must live outside \$REPO_ROOT (CH-035, CH-032 condition 6)." >&2
        exit 4
        ;;
esac

mkdir -p "$BACKUP_DIR"

STAMP="$(date +%Y%m%d)"
DEST="$BACKUP_DIR/captrader-$STAMP.db"
TMP="$DEST.partial"

# Online backup via Python stdlib — works while the main process holds the DB open.
"$PY" - "$DB_PATH" "$TMP" <<'PY'
import sqlite3, sys
src_path, dst_path = sys.argv[1], sys.argv[2]
src = sqlite3.connect(src_path)
try:
    dst = sqlite3.connect(dst_path)
    try:
        src.backup(dst)
    finally:
        dst.close()
finally:
    src.close()
PY

mv -f "$TMP" "$DEST"
echo "captrader-backup: wrote $DEST ($(du -h "$DEST" | cut -f1))"

# Retention prune. find -mtime +N matches files modified more than N*24h ago.
find "$BACKUP_DIR" -maxdepth 1 -type f -name 'captrader-*.db' -mtime +"$RETENTION_DAYS" -print -delete \
    | sed 's/^/captrader-backup: pruned /'

exit 0
