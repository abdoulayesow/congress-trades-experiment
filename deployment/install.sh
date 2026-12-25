#!/usr/bin/env bash
# Install the CapTrader systemd user units into ~/.config/systemd/user/.
# Idempotent — safe to re-run. Does NOT enable or start the main service;
# Phase 1 kickoff is an explicit operator decision.
#
# Units installed:
#   - captrader.service          (main bot — paper mode by default)
#   - captrader-backup.service   (oneshot SQLite snapshot, CH-004)
#   - captrader-backup.timer     (daily trigger for the backup oneshot)

set -euo pipefail

SERVICE_NAME=captrader.service
BACKUP_SERVICE_NAME=captrader-backup.service
BACKUP_TIMER_NAME=captrader-backup.timer
USER_UNIT_DIR="$HOME/.config/systemd/user"

# 1. Sanity check — must be run from the project root.
if [[ ! -f "main.py" || ! -f ".env" || ! -x "venv/bin/python" ]]; then
    echo "ERROR: install.sh must be run from the CapTrader project root." >&2
    echo "Expected to find: main.py, .env, venv/bin/python in \$(pwd)" >&2
    echo "Current directory: $(pwd)" >&2
    exit 1
fi

REPO_ROOT="$(pwd)"

install_unit() {
    local name="$1"
    local source="$REPO_ROOT/deployment/$name"
    local target="$USER_UNIT_DIR/$name"

    if [[ ! -f "$source" ]]; then
        echo "ERROR: $source not found." >&2
        exit 1
    fi

    if [[ -e "$target" || -L "$target" ]]; then
        echo "Existing unit found at $target — replacing."
        rm -f "$target"
    fi
    ln -s "$source" "$target"
    echo "Installed: $target -> $source"
}

# 2. Ensure target directory exists.
mkdir -p "$USER_UNIT_DIR"

# 3. Symlink each unit into the user systemd dir.
install_unit "$SERVICE_NAME"
install_unit "$BACKUP_SERVICE_NAME"
install_unit "$BACKUP_TIMER_NAME"

# 4. Make systemd aware of the new units.
systemctl --user daemon-reload

# 5. Syntax-verify the rendered units.
if ! systemd-analyze --user verify \
        "$USER_UNIT_DIR/$SERVICE_NAME" \
        "$USER_UNIT_DIR/$BACKUP_SERVICE_NAME" \
        "$USER_UNIT_DIR/$BACKUP_TIMER_NAME"; then
    echo "ERROR: systemd-analyze reported issues with the unit files." >&2
    exit 1
fi

# 5b. Backup timer is safe to enable+start unconditionally — it has no live-trade
#     side effects, and Phase 1-extended depends on it being in place before the
#     main service is re-armed (CH-004 mitigation).
systemctl --user enable --now "$BACKUP_TIMER_NAME"
echo "Backup timer enabled: $(systemctl --user is-active "$BACKUP_TIMER_NAME") / $(systemctl --user is-enabled "$BACKUP_TIMER_NAME")"

# 6. Next-step instructions.
LINGER_STATE="$(loginctl show-user "$USER" 2>/dev/null | awk -F= '/^Linger=/ {print $2}' || true)"

cat <<EOF

CapTrader systemd units installed in $USER_UNIT_DIR:
  - $SERVICE_NAME              (main bot — paper mode by default; NOT started)
  - $BACKUP_SERVICE_NAME       (oneshot SQLite backup; triggered by timer)
  - $BACKUP_TIMER_NAME         (enabled + started — daily 22:30 local snapshot)

Lingering status: ${LINGER_STATE:-unknown}

Next steps — run these when you're ready to start Phase 1 paper observation:

EOF

if [[ "$LINGER_STATE" != "yes" ]]; then
    cat <<EOF
  1. Enable session-independent running (survives logout and reboots):
       loginctl enable-linger \$USER      # one-time; may prompt for password

EOF
fi

cat <<EOF
  2. Start + enable so it kicks off on boot:
       systemctl --user enable --now captrader

  3. Watch it start:
       systemctl --user status captrader
       journalctl --user -u captrader -f     # systemd events + WARNINGs
       tail -f logs/captrader.log            # full app-level log

  4. Confirm suspend is being inhibited while the service runs:
       systemd-inhibit --list                # look for a captrader row

  5. Verify the daily backup timer schedule (already enabled by this script):
       systemctl --user list-timers captrader-backup.timer
       ls -lh backups/                       # daily captrader-YYYYMMDD.db snapshots

To stop the bot later: systemctl --user stop captrader
To disable kick-off on boot: systemctl --user disable captrader
To trigger an ad-hoc backup: systemctl --user start captrader-backup.service

EOF
