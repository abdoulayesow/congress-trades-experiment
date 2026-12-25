#!/usr/bin/env bash
# Archive the CH-032 condition-6 must-not-delete artifacts outside the working tree.
#
# Condition 6 states that no API key may be revoked until the congressional
# archive and the Alpaca bar caches are verified. On 2026-09-02 that could not
# be certified: the 161 MB bar cache existed ONLY in the working tree (it is
# gitignored because it is regenerable — but it is regenerable only with a live
# Quiver/Alpaca key, which a stopped program cancels), and the DB backups lived
# INSIDE the tree they were protecting. See CH-035.
#
# This is a one-shot archival, not a timer. The artifacts are static: the bulk
# congressional archive is a frozen 2015-2026 pull, and the bar cache only
# grows when a study runs. Re-run it after any study that extends the cache.
#
# Every copy is verified by SHA-256 AFTER writing. A copy that is not verified
# is not a backup, which is the entire finding this script answers.
#
# Usage:  deployment/archive_artifacts.sh [DEST]
#   DEST defaults to $CAPTRADER_ARCHIVE_DIR, then to /data/captrader-archive
#   (a separate physical disk on the Omen), then to ~/.local/share/captrader/archive.
#
# Usage:  deployment/archive_artifacts.sh --check [DEST]
#   Archives nothing. Recomputes the source checksums and compares them to the
#   manifest the last archival wrote, so divergence is DETECTED rather than
#   remembered. This mode exists because the header above used to say "re-run
#   it after any study that extends the cache" and nobody did: the two insider
#   studies ran on 2026-09-03/04 and ~1.03 GB sat unarchived for six weeks,
#   found only when someone tried to USE condition 6 rather than cite it.
#   A note telling a human to re-run something is not a control.
#
# Exit codes: 0 all verified; 4 destination inside the working tree;
#             5 a checksum mismatch (the copy is NOT trustworthy); 6 nothing to
#             archive; 7 --check found the archive stale or absent.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

CHECK_ONLY=0
if [[ "${1:-}" == "--check" ]]; then
    CHECK_ONLY=1
    shift
fi

if [[ -n "${1:-}" ]]; then
    DEST="$1"
elif [[ -n "${CAPTRADER_ARCHIVE_DIR:-}" ]]; then
    DEST="${CAPTRADER_ARCHIVE_DIR}"
elif [[ -d /data && -w /data ]]; then
    DEST="/data/captrader-archive"
else
    DEST="$HOME/.local/share/captrader/archive"
fi

case "$(readlink -m "$DEST")/" in
    "$REPO_ROOT"/*)
        echo "ERROR: destination ($DEST) is inside the working tree." >&2
        echo "       An archive inside the thing it protects is not an archive." >&2
        exit 4
        ;;
esac

# Artifacts named by CH-032 condition 6 that are NOT already durable in git.
# congress_bulk.csv.gz IS on master, so it is archived here as a convenience
# copy rather than as its primary protection.
# Whole directories, not named files. The first version of this list named
# research/data/archive/congress_bulk.csv.gz individually, and the two insider
# studies then wrote nine more files beside it on 2026-09-03 and 09-04 — none
# of which this script knew about. A list of names goes stale silently; a list
# of directories does not.
ARTIFACTS=(
    "research/data/cache"      # Alpaca bar caches, gitignored, regenerable
                               # only with a live key — which is the point
    "research/data/archive"    # congress_bulk.csv.gz (also on master) plus the
                               # insider study outputs: the evidentiary base of
                               # INSIDER_STUDY.md and INSIDER_STUDY_2.md
)

# ---- --check: is the archive still a faithful copy of the tree? ----------
if [[ $CHECK_ONLY -eq 1 ]]; then
    manifest="$DEST/MANIFEST.sha256"
    if [[ ! -f "$manifest" ]]; then
        echo "STALE: no manifest at $manifest — nothing has been archived." >&2
        exit 7
    fi
    tmp_now="$(mktemp)"
    trap 'rm -f "$tmp_now"' EXIT
    for rel in "${ARTIFACTS[@]}"; do
        [[ -e "$REPO_ROOT/$rel" ]] || continue
        ( cd "$REPO_ROOT" && find "$rel" -type f -print0 | sort -z \
            | xargs -0 sha256sum ) >> "$tmp_now"
    done
    if ! diff -q "$tmp_now" "$manifest" >/dev/null; then
        echo "STALE: the working tree no longer matches $manifest." >&2
        echo "       Re-run: deployment/archive_artifacts.sh" >&2
        diff "$tmp_now" "$manifest" | head -20 >&2 || true
        exit 7
    fi
    echo "captrader-archive: CURRENT — $(wc -l < "$manifest") file(s) match $manifest"
    exit 0
fi

mkdir -p "$DEST"
echo "captrader-archive: destination $DEST"
echo "captrader-archive: source      $REPO_ROOT"

found=0
for rel in "${ARTIFACTS[@]}"; do
    src="$REPO_ROOT/$rel"
    if [[ ! -e "$src" ]]; then
        echo "captrader-archive: SKIP $rel (absent)"
        continue
    fi
    found=1
    mkdir -p "$DEST/$(dirname "$rel")"
    # --archive preserves mtimes so a later re-run is cheap; --delete keeps the
    # copy faithful rather than accumulating files the source no longer has.
    rsync --archive --delete --quiet "$src" "$DEST/$(dirname "$rel")/"
    echo "captrader-archive: copied $rel ($(du -sh "$src" | cut -f1))"
done

if [[ $found -eq 0 ]]; then
    echo "ERROR: no artifacts found to archive." >&2
    exit 6
fi

# ---- verification: checksum every regular file on both sides and compare ----
echo "captrader-archive: verifying..."
manifest="$DEST/MANIFEST.sha256"
tmp_src="$(mktemp)"; tmp_dst="$(mktemp)"
trap 'rm -f "$tmp_src" "$tmp_dst"' EXIT

for rel in "${ARTIFACTS[@]}"; do
    [[ -e "$REPO_ROOT/$rel" ]] || continue
    ( cd "$REPO_ROOT" && find "$rel" -type f -print0 | sort -z \
        | xargs -0 sha256sum ) >> "$tmp_src"
    ( cd "$DEST"      && find "$rel" -type f -print0 | sort -z \
        | xargs -0 sha256sum ) >> "$tmp_dst"
done

if ! diff -q "$tmp_src" "$tmp_dst" >/dev/null; then
    echo "ERROR: checksum mismatch — the copy is NOT trustworthy." >&2
    diff "$tmp_src" "$tmp_dst" | head -20 >&2 || true
    exit 5
fi

cp "$tmp_src" "$manifest"
files=$(wc -l < "$manifest")
echo "captrader-archive: VERIFIED $files file(s), sha256 manifest at $manifest"
echo "captrader-archive: total $(du -sh "$DEST" | cut -f1)"
exit 0
