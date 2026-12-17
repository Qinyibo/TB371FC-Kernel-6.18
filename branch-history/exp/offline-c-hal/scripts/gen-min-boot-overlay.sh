#!/bin/bash
# Generate a minimal-boot vendor overlay from a service list.
#
# Reads the vendor tree (read-only) and a list file, writes:
#
#   <out>/overlay/etc/init/<rc>   original file with only the target service
#                                 blocks removed (everything else byte-identical)
#   <out>/backup/etc/init/<rc>    byte-identical copy of the original
#   <out>/replaced-files.tsv      service(s) / path / original sha256 / sizes /
#                                 removed line count / kept service names
#   <out>/revert.sh               restore + per-file sha256 verification
#   <out>/SHA256SUMS              hashes of everything above
#   <out>/README.md               how to apply and revert
#
# It never writes to the vendor tree, never touches a device, never flashes.
#
# Why not a whole-file stub: real rc files also carry `on` trigger blocks.
# qvrd_vndr.rc creates /data/vendor/qvr in `on post-fs-data` and fixes
# vblankoffdelay ownership in `on boot`; sxrd.rc creates /data/vendor/sxr.
# Stubbing those files silently deleted those actions. Only the named service
# blocks are removed now, and scripts/check-rc-semantics.py proves it.
#
# Why not just add `disabled`: init honours an explicit `start <name>` even for
# a disabled service, and vendor.sensors is started that way from init.target.rc.
#
# Usage:
#   gen-min-boot-overlay.sh --tree <vendor-tree> --list <list-file> --out <dir>
set -euo pipefail

TREE=""; LIST=""; OUT=""; MARKER="# [tb371fc-min-boot]"
while [ $# -gt 0 ]; do
  case "$1" in
    --tree) TREE="$2"; shift 2 ;;
    --list) LIST="$2"; shift 2 ;;
    --out) OUT="$2"; shift 2 ;;
    --marker) MARKER="$2"; shift 2 ;;
    -h|--help) sed -n '2,30p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done
[ -n "$TREE" ] || { echo "--tree is required" >&2; exit 2; }
[ -n "$LIST" ] || { echo "--list is required" >&2; exit 2; }
[ -n "$OUT" ] || { echo "--out is required" >&2; exit 2; }
[ -d "$TREE/etc/init" ] || { echo "not a vendor tree: $TREE" >&2; exit 2; }
[ -f "$LIST" ] || { echo "no such list: $LIST" >&2; exit 2; }

PROFILE_NAME=$(basename "$LIST" .list)

mkdir -p "$OUT/overlay" "$OUT/backup"
: > "$OUT/replaced-files.tsv"
printf 'service\trc_path\torig_sha256\torig_bytes\toverlay_bytes\tremoved_lines\tkept_services\n' \
  >> "$OUT/replaced-files.tsv"

# ---- read the list, grouping services by rc file
declare -A FILE_SERVICES=()
declare -A FILE_ORDER=()
n_entries=0
while IFS=$'\t' read -r svc rc _rest; do
  svc=$(printf '%s' "$svc" | sed 's/[[:space:]]*$//')
  rc=$(printf '%s' "$rc" | sed 's/[[:space:]]*$//')
  case "$svc" in ''|'#'*) continue ;; esac
  [ -n "$rc" ] || { echo "malformed list line (no rc path): $svc" >&2; exit 2; }
  n_entries=$((n_entries + 1))
  if [ -z "${FILE_SERVICES[$rc]+x}" ]; then
    FILE_SERVICES[$rc]="$svc"
    FILE_ORDER[${#FILE_ORDER[@]}]="$rc"
  else
    FILE_SERVICES[$rc]="${FILE_SERVICES[$rc]} $svc"
  fi
done < "$LIST"
[ "$n_entries" -gt 0 ] || { echo "list has no entries: $LIST" >&2; exit 2; }

# ---- every listed rc must exist
fail=0
for i in "${!FILE_ORDER[@]}"; do
  rc="${FILE_ORDER[$i]}"
  [ -f "$TREE/$rc" ] || { echo "MISSING  $rc" >&2; fail=1; }
done
[ "$fail" -eq 0 ] || { echo; echo "aborted: list refers to rc files that do not exist" >&2; exit 1; }

# ---- transform one file at a time, removing only the listed service blocks
for i in "${!FILE_ORDER[@]}"; do
  rc="${FILE_ORDER[$i]}"
  src="$TREE/$rc"
  svcs="${FILE_SERVICES[$rc]}"
  mkdir -p "$OUT/backup/$(dirname "$rc")" "$OUT/overlay/$(dirname "$rc")"
  cp -a "$src" "$OUT/backup/$rc"

  args=(--in "$src" --out "$OUT/overlay/$rc" --marker-prefix "$MARKER")
  for svc in $svcs; do args+=(--remove "$svc"); done
  if ! report=$(python3 scripts/remove-rc-service.py "${args[@]}"); then
    echo "FAILED   could not transform $rc (see the message above)" >&2
    exit 1
  fi

  sha=$(sha256sum "$src" | cut -d' ' -f1)
  bytes=$(stat -c %s "$src")
  obytes=$(stat -c %s "$OUT/overlay/$rc")
  removed=$(printf '%s' "$report" | python3 -c \
    'import json,sys; d=json.load(sys.stdin); print(sum(r["lines"] for r in d["removed"]))')
  kept=$(printf '%s' "$report" | python3 -c \
    'import json,sys; d=json.load(sys.stdin); print(",".join(d["kept_services"]) or "-")')

  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$svcs" "$rc" "$sha" "$bytes" "$obytes" \
         "$removed" "$kept" >> "$OUT/replaced-files.tsv"
  printf 'edit  %-58s %s (removed %s line(s), kept services: %s)\n' \
         "$rc" "$svcs" "$removed" "$kept"
done

# ---- revert kit
cat > "$OUT/revert.sh" <<'REVERT'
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
REVERT
chmod +x "$OUT/revert.sh"

cat > "$OUT/README.md" <<README
# min-boot vendor candidate ($PROFILE_NAME)

Generated by scripts/gen-min-boot-overlay.sh from
\`$(basename "$LIST")\`. Nothing here has been flashed or run on a device.

What the overlay does: for each listed rc file it removes only the named
\`service\` blocks and leaves one marker comment in their place. Every other
line of the file - \`on\` trigger blocks, \`import\` lines, other services,
comments - is byte-identical to the original.

* overlay/  - edited rc files mirroring the vendor tree root (overlay/etc/init/...)
* backup/   - byte-identical copies of every original file
* replaced-files.tsv - service(s), path, original sha256, sizes, removed line
  count, and which services the file still defines
* revert.sh - restores the backups into a staging tree and re-checks sha256

Apply to a copy of the tree:

    cp -a <vendor-tree> /var/tmp/vendor-min-a
    cp -a overlay/etc /var/tmp/vendor-min-a/

Revert:

    ./revert.sh /var/tmp/vendor-min-a

Image-level revert is unchanged from test-077: re-flash the previous vendor raw
(vendor-074.raw or vendor-graphics-v1.raw).
README

( cd "$OUT" && sha256sum replaced-files.tsv revert.sh README.md > SHA256SUMS )
( cd "$OUT" && find overlay backup -type f -print0 | sort -z | xargs -0 sha256sum >> SHA256SUMS )

echo
echo "list entries      : $n_entries"
echo "isolated services : $(awk 'NR>1 && $1!="" {n+=split($1,a," ")} END{print n+0}' "$OUT/replaced-files.tsv")"
echo "edited rc files   : $(( $(wc -l < "$OUT/replaced-files.tsv") - 1 ))"
echo "candidate written to $OUT"
echo "no device was touched."
