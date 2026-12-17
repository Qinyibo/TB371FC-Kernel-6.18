#!/bin/bash
# Restore every rc file this candidate edited and verify the original hashes.
# Point it at a staging copy of the vendor tree, never at a live device.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
TARGET="${1:?usage: revert.sh <vendor-tree-to-restore>}"
fail=0
while IFS=$'\t' read -r svc rc sha rest; do
  [ "$svc" = "service" ] && continue
  [ -n "$rc" ] || continue
  cp -a "$HERE/backup/$rc" "$TARGET/$rc"
  got=$(sha256sum "$TARGET/$rc" | cut -d' ' -f1)
  if [ "$got" = "$sha" ]; then
    printf 'restored %-58s sha256 OK\n' "$rc"
  else
    printf 'restored %-58s sha256 MISMATCH (%s != %s)\n' "$rc" "$got" "$sha"
    fail=1
  fi
done < "$HERE/replaced-files.tsv"
[ "$fail" -eq 0 ] || { echo "revert finished with mismatches" >&2; exit 1; }
echo "revert complete"
