#!/bin/bash
# One command, one verdict: exercise the min-a candidate end to end.
#
#   1. stats      the 203/206/3 numbers in HAL-INVENTORY.md still match the tree
#   2. generate   build the overlay from the list into a scratch directory
#   3. structure  overlay <-> backup <-> replaced-files.tsv agree; backup sha256
#                 equals the tree original; the overlay really changed the file
#   4. semantics  for every edited rc: target service gone, every other service,
#                 every `on` block, every import and every other line preserved
#                 byte-for-byte; required actions from the preserve spec present
#   5. rc syntax  overlay and original pass the static rc check
#   6. roundtrip  stage -> apply overlay -> revert -> every file byte-identical
#
# Everything happens under a scratch directory. The vendor tree is only read.
# No device, no flash, no vendor write.
#
# Usage: test-min-boot-candidate.sh [--keep] [--list <list>] [--tree <tree>]
#                                   [--candidate <dir>]
#
# --candidate validates an existing candidate directory instead of generating a
# fresh one; that is how the negative test proves the harness can fail.
set -uo pipefail
cd "$(dirname "$0")/.."

TREE="${TREE:-/var/tmp/tb371fc-los23-local-20261128/minigbm-transport/tree}"
LIST="${LIST:-configs/tb371fc-min-boot-min-a.list}"
PRESERVE="${PRESERVE:-configs/tb371fc-min-boot-preserve.tsv}"
MARKER="# [tb371fc-min-boot]"
KEEP=0
GIVEN_CANDIDATE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --keep) KEEP=1; shift ;;
    --list) LIST="$2"; shift 2 ;;
    --tree) TREE="$2"; shift 2 ;;
    --candidate) GIVEN_CANDIDATE="$2"; shift 2 ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

SCRATCH="${SCRATCH:-/var/tmp/tb371fc-min-boot-selftest}"
OUT="$SCRATCH/candidate"
STAGE="$SCRATCH/stage"
rm -rf "$SCRATCH"; mkdir -p "$SCRATCH"
if [ -n "$GIVEN_CANDIDATE" ]; then
  OUT=$(cd "$GIVEN_CANDIDATE" && pwd)
fi

FAILED=0
declare -a RESULTS=()

step() { printf '\n\033[1m== %s ==\033[0m\n' "$1"; }
ok()   { printf '  PASS  %s\n' "$*"; RESULTS+=("PASS  $*"); }
bad()  { printf '  FAIL  %s\n' "$*"; RESULTS+=("FAIL  $*"); FAILED=$((FAILED + 1)); }

# ---------------------------------------------------------------- preflight
step "0. preflight"
if [ ! -d "$TREE/etc/init" ]; then
  echo "FATAL: vendor tree not reachable: $TREE" >&2
  echo "set TREE=... or pass --tree" >&2
  exit 2
fi
[ -f "$LIST" ] || { echo "FATAL: no such list: $LIST" >&2; exit 2; }
ok "tree readable: $TREE"
n_desired=$(grep -cvE '^[[:space:]]*(#|$)' "$LIST")
n_rc_desired=$(grep -vE '^[[:space:]]*(#|$)' "$LIST" | cut -f2 | sort -u | wc -l)
ok "list: $LIST ($n_desired entries, $n_rc_desired rc files)"

# ---------------------------------------------------------------- 1. stats
step "1. inventory statistics consistency"
if bash scripts/check-hal-stats.sh > "$SCRATCH/stats.log" 2>&1; then
  ok "$(grep -m1 'authoritative service count' "$SCRATCH/stats.log")"
else
  bad "check-hal-stats.sh failed"
  sed 's/^/    /' "$SCRATCH/stats.log"
fi

# ---------------------------------------------------------------- 2. generate
step "2. generate overlay from the list"
if [ -n "$GIVEN_CANDIDATE" ]; then
  ok "using given candidate: $OUT"
elif bash scripts/gen-min-boot-overlay.sh --tree "$TREE" --list "$LIST" --out "$OUT" \
       > "$SCRATCH/gen.log" 2>&1; then
  ok "$(grep -m1 'isolated services' "$SCRATCH/gen.log" | sed 's/^ *//')"
  ok "$(grep -m1 'edited rc files' "$SCRATCH/gen.log" | sed 's/^ *//')"
else
  bad "generator exited non-zero"
  sed 's/^/    /' "$SCRATCH/gen.log"
fi

if [ ! -f "$OUT/replaced-files.tsv" ]; then
  echo "FATAL: no candidate produced, stopping" >&2
  printf '%s\n' "${RESULTS[@]}"
  exit 1
fi

# ---------------------------------------------------------------- 3. structure
step "3. structure: overlay <-> backup <-> manifest"
mapfile -t TSV_RC < <(awk -F'\t' 'NR>1 && $2!="" {print $2}' "$OUT/replaced-files.tsv" | sort)
mapfile -t OVL_RC < <(cd "$OUT/overlay" && find . -name '*.rc' | sed 's|^\./||' | sort)
mapfile -t BAK_RC < <(cd "$OUT/backup" && find . -name '*.rc' | sed 's|^\./||' | sort)

[ "${#TSV_RC[@]}" -eq "$n_rc_desired" ] \
  && ok "manifest rc count ${#TSV_RC[@]} == list rc count $n_rc_desired" \
  || bad "manifest rc count ${#TSV_RC[@]} != list rc count $n_rc_desired"

[ "${#OVL_RC[@]}" -eq "$n_rc_desired" ] \
  && ok "overlay rc count ${#OVL_RC[@]} == $n_rc_desired" \
  || bad "overlay rc count ${#OVL_RC[@]} != $n_rc_desired"

[ "${#BAK_RC[@]}" -eq "$n_rc_desired" ] \
  && ok "backup rc count ${#BAK_RC[@]} == $n_rc_desired" \
  || bad "backup rc count ${#BAK_RC[@]} != $n_rc_desired"

diff <(printf '%s\n' "${TSV_RC[@]}") <(printf '%s\n' "${OVL_RC[@]}") > /dev/null \
  && ok "manifest paths == overlay paths" \
  || { bad "manifest paths != overlay paths"; diff <(printf '%s\n' "${TSV_RC[@]}") <(printf '%s\n' "${OVL_RC[@]}") | sed 's/^/    /'; }

diff <(printf '%s\n' "${TSV_RC[@]}") <(printf '%s\n' "${BAK_RC[@]}") > /dev/null \
  && ok "manifest paths == backup paths" \
  || { bad "manifest paths != backup paths"; diff <(printf '%s\n' "${TSV_RC[@]}") <(printf '%s\n' "${BAK_RC[@]}") | sed 's/^/    /'; }

bad_files=0
svc_total=0
while IFS=$'\t' read -r svc rc sha bytes obytes removed kept; do
  [ "$svc" = "service" ] && continue
  [ -n "$rc" ] || continue
  svc_total=$((svc_total + $(printf '%s' "$svc" | wc -w)))

  want=$(sha256sum "$TREE/$rc" | cut -d' ' -f1)
  have=$(sha256sum "$OUT/backup/$rc" | cut -d' ' -f1)
  [ "$want" = "$sha" ] || { bad "backup sha256 != manifest for $rc"; bad_files=$((bad_files+1)); }
  [ "$have" = "$sha" ] || { bad "backup sha256 != tree original for $rc"; bad_files=$((bad_files+1)); }

  [ "$(stat -c %s "$OUT/backup/$rc")" = "$bytes" ] \
    || { bad "backup size != manifest for $rc"; bad_files=$((bad_files+1)); }

  [ "$(stat -c %s "$OUT/overlay/$rc")" = "$obytes" ] \
    || { bad "overlay size != manifest for $rc"; bad_files=$((bad_files+1)); }

  cmp -s "$OUT/overlay/$rc" "$OUT/backup/$rc" \
    && { bad "overlay is identical to the original, nothing was isolated: $rc"; bad_files=$((bad_files+1)); }

  grep -qF "$MARKER removed service" "$OUT/overlay/$rc" \
    || { bad "overlay has no marker for $rc"; bad_files=$((bad_files+1)); }
done < "$OUT/replaced-files.tsv"
[ "$bad_files" -eq 0 ] && ok "backup/overlay/manifest agree for every rc file" \
                       || bad "$bad_files per-file inconsistencies"

[ "$svc_total" -eq "$n_desired" ] \
  && ok "services covered $svc_total == list entries $n_desired" \
  || bad "services covered $svc_total != list entries $n_desired"

bad_decl=0
while IFS=$'\t' read -r svc rc _rest; do
  case "$svc" in ''|'#'*) continue ;; esac
  grep -qE "^service[[:space:]]+${svc//./\\.}([[:space:]]|$)" "$TREE/$rc" \
    || { bad "list names $svc but $rc does not declare it"; bad_decl=$((bad_decl+1)); }
done < "$LIST"
[ "$bad_decl" -eq 0 ] && ok "every listed service is declared in its rc file"

# ---------------------------------------------------------------- 4. semantics
step "4. semantics: only the listed services were removed"
sem_fail=0
while IFS=$'\t' read -r svc rc _rest; do
  [ "$svc" = "service" ] && continue
  [ -n "$rc" ] || continue
  mapping=$(awk -F'\t' -v p="$rc" 'NR>1 && $2==p {print $1}' "$OUT/replaced-files.tsv")
  [ -n "$mapping" ] || { bad "no manifest row for $rc"; sem_fail=$((sem_fail+1)); continue; }
  args=()
  for s in $mapping; do args+=(--removed "$s"); done
  out=$(python3 scripts/check-rc-semantics.py \
          --original "$OUT/backup/$rc" \
          --overlay "$OUT/overlay/$rc" \
          "${args[@]}" \
          --marker-prefix "$MARKER" \
          --require-file "$PRESERVE" 2>&1)
  rc_status=$?
  if [ $rc_status -eq 0 ]; then
    ok "$rc: $(printf '%s' "$out" | grep -c 'PASS') checks, all pass"
  else
    bad "$rc semantics failed"
    printf '%s\n' "$out" | sed 's/^/    /'
    sem_fail=$((sem_fail+1))
  fi
done < <(awk -F'\t' 'NR>1 && $2!="" {print $1"\t"$2}' "$OUT/replaced-files.tsv")

# explicit review items 4 and 5, driven by the preserve spec so that a profile
# which does not touch those files simply skips them instead of failing
if [ -f "$PRESERVE" ]; then
  while IFS=$'\t' read -r spec_rc trigger needle; do
    case "$spec_rc" in ''|'#'*) continue ;; esac
    [ -n "$needle" ] || continue
    ovl="$OUT/overlay/etc/init/$(basename "$spec_rc")"
    [ -f "$ovl" ] || continue
    if grep -qF "$needle" "$ovl"; then
      ok "preserved in $(basename "$spec_rc"): $needle"
    else
      bad "missing from $(basename "$spec_rc"): $needle"
      sem_fail=$((sem_fail+1))
    fi
  done < "$PRESERVE"
fi

# ---------------------------------------------------------------- 5. rc syntax
step "5. rc syntax (static)"
mapfile -t OVL_FILES < <(cd "$OUT/overlay" && find . -name '*.rc' | sed 's|^\./||' | sort)
if python3 scripts/check-init-rc.py --kind vendor --quiet \
      $(printf "$OUT/overlay/%s " "${OVL_FILES[@]}") > "$SCRATCH/rc-overlay.log" 2>&1; then
  ok "overlay files parse as rc"
else
  bad "overlay rc syntax check failed"
  sed 's/^/    /' "$SCRATCH/rc-overlay.log"
fi

if python3 scripts/check-init-rc.py --kind vendor --quiet \
      $(printf "$OUT/backup/%s " "${OVL_FILES[@]}") > "$SCRATCH/rc-vendor.log" 2>&1; then
  ok "original rc files parse (structure only)"
else
  bad "original rc syntax check reported errors"
  sed 's/^/    /' "$SCRATCH/rc-vendor.log"
fi

# ---------------------------------------------------------------- 6. roundtrip
step "6. round-trip: stage -> apply -> revert -> compare"
mkdir -p "$STAGE"
cp -a "$TREE/etc" "$STAGE/" 2>/dev/null || { bad "could not stage etc from the tree"; }
before=$( cd "$STAGE" && find . -type f -name '*.rc' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1 )
ok "staged $(cd "$STAGE" && find . -name '*.rc' | wc -l) rc files from the tree"

cp -a "$OUT/overlay/etc" "$STAGE/"
applied=0; applied_bad=0
while IFS=$'\t' read -r svc rc sha _rest; do
  [ "$svc" = "service" ] && continue
  [ -n "$rc" ] || continue
  if cmp -s "$STAGE/$rc" "$OUT/overlay/$rc"; then
    applied=$((applied+1))
  else
    applied_bad=$((applied_bad+1))
    bad "overlay did not take effect for $rc"
  fi
done < "$OUT/replaced-files.tsv"
[ "$applied_bad" -eq 0 ] && ok "overlay applied to $applied file(s)"

if bash "$OUT/revert.sh" "$STAGE" > "$SCRATCH/revert.log" 2>&1; then
  ok "revert.sh reported success ($(grep -c 'sha256 OK' "$SCRATCH/revert.log") files restored)"
else
  bad "revert.sh exited non-zero"
  sed 's/^/    /' "$SCRATCH/revert.log"
fi

after=$( cd "$STAGE" && find . -type f -name '*.rc' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1 )
[ "$before" = "$after" ] \
  && ok "whole staged rc tree byte-identical to the pre-apply state" \
  || bad "staged rc tree differs after revert"

rt_bad=0
while IFS=$'\t' read -r svc rc sha _rest; do
  [ "$svc" = "service" ] && continue
  [ -n "$rc" ] || continue
  got=$(sha256sum "$STAGE/$rc" | cut -d' ' -f1)
  [ "$got" = "$sha" ] || { bad "restored $rc sha256 mismatch"; rt_bad=$((rt_bad+1)); }
done < "$OUT/replaced-files.tsv"
[ "$rt_bad" -eq 0 ] && ok "every restored file matches its original sha256"

# ---------------------------------------------------------------- verdict
step "verdict"
printf '%s\n' "${RESULTS[@]}" | sed 's/^/  /'
echo
if [ "$FAILED" -eq 0 ]; then
  echo "RESULT: PASS  (${#RESULTS[@]} checks, 0 failed)"
  [ "$KEEP" -eq 1 ] && echo "scratch kept at $SCRATCH"
  [ "$KEEP" -eq 1 ] || rm -rf "$SCRATCH"
  exit 0
else
  echo "RESULT: FAIL  (${#RESULTS[@]} checks, $FAILED failed)"
  echo "scratch kept at $SCRATCH"
  exit 1
fi
