#!/bin/bash
# Emit the authoritative HAL inventory statistics as stable, sorted key=value
# lines. Every number that appears in HAL-INVENTORY.md comes from here.
#
# Usage: hal-stats.sh <vendor-tree-root> [tier-counts.txt]
#
# With the optional tier file the classifier counts are appended as tier.T0..T4,
# so one block covers both the tree-derived numbers and the classification.
# scripts/check-hal-stats.sh recomputes this and compares it with the
# `<!-- stats:begin -->` block in the document.
set -euo pipefail
ROOT="${1:?usage: hal-stats.sh <vendor-tree-root> [tier-counts.txt]}"
TIERS="${2:-}"
# Resolve the tier file BEFORE cd, otherwise a relative path breaks silently and
# the tier.* keys just disappear (which is how the first version of this script
# reported a tier sum of 0).
if [ -n "$TIERS" ]; then
  case "$TIERS" in
    /*) : ;;
    *) TIERS="$(cd "$(dirname "$TIERS")" && pwd)/$(basename "$TIERS")" ;;
  esac
fi
cd "$ROOT"

mapfile -t FILES < <(find etc/init -name '*.rc' -type f | sort)

decls=$(grep -hE '^service[[:space:]]' "${FILES[@]}" | wc -l)
uniq=$(grep -hE '^service[[:space:]]' "${FILES[@]}" | awk '{print $2}' | sort -u | wc -l)

{
  echo "rc.files.parsed=${#FILES[@]}"
  echo "rc.files.with_service=$(grep -l '^service' "${FILES[@]}" | wc -l)"
  echo "rc.files.without_service=$(comm -23 <(printf '%s\n' "${FILES[@]}") <(grep -l '^service' "${FILES[@]}" | sort) | wc -l)"
  echo "rc.imports.total=$(grep -h '^import ' "${FILES[@]}" 2>/dev/null | awk '{print $2}' | sort -u | wc -l)"
  echo "rc.imports.missing=$(grep -h '^import ' "${FILES[@]}" 2>/dev/null | awk '{print $2}' | sort -u | while read -r t; do [ -f ".${t#/vendor}" ] || echo x; done | wc -l)"
  echo "service.declarations=${decls}"
  echo "service.unique=${uniq}"
  echo "service.duplicated_names=$((decls - uniq))"

  python3 - <<'PY'
import glob, xml.etree.ElementTree as ET

pkgs = set()
r = ET.parse("etc/vintf/manifest.xml").getroot()
for hal in r.iter():
    if hal.tag.split("}")[-1] == "hal":
        n = hal.findtext("{*}name")
        if n:
            pkgs.add(n.strip())
print("vintf.main_manifest.packages=%d" % len(pkgs))

frag = sorted(glob.glob("etc/vintf/manifest/*.xml"))
print("vintf.fragment_files=%d" % len(frag))

vs = set()
for p in frag:
    r = ET.parse(p).getroot()
    for hal in r.iter():
        if hal.tag.split("}")[-1] == "hal":
            n = hal.findtext("{*}name")
            v = hal.findtext("{*}version")
            if n:
                vs.add((n.strip(), (v or "").strip()))
print("vintf.fragment_hal_entries=%d" % len(vs))
PY

  echo "hw.modules.lib=$(ls lib/hw/*.so 2>/dev/null | wc -l)"
  echo "hw.modules.lib64=$(ls lib64/hw/*.so 2>/dev/null | wc -l)"
  echo "seccomp.policies=$(ls etc/seccomp_policy/*.policy 2>/dev/null | wc -l)"
  echo "apex.vendor=$(ls -d apex/*.apex 2>/dev/null | wc -l)"
  echo "sdk.board_first_api_level=$(grep -m1 '^ro.board.first_api_level=' build.prop | cut -d= -f2)"

  if [ -n "$TIERS" ] && [ -f "$TIERS" ]; then
    awk -F'|' '/^\| T[0-9]/ {
      tier=$2; n=$3
      gsub(/[ \t]/, "", tier); gsub(/[ \t]/, "", n)
      printf "tier.%s=%s\n", tier, n
    }' "$TIERS"
  fi
} | sort
