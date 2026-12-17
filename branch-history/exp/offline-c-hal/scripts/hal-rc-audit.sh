#!/bin/bash
# Audit the vendor init rc file set: how many files, how many define services,
# and whether every `import` target actually exists in the tree. Read-only.
#
# The dangling-import question matters: init silently continues on a missing
# import, so a missing file looks like "those services are simply not defined"
# rather than an error.
#
# NOTE: scan etc/init recursively exactly once. Passing both `etc/init` and
# `etc/init/hw` to grep -r double-counts the hw files and makes every service in
# them look duplicated.
set -euo pipefail
ROOT="${1:?usage: hal-rc-audit.sh <vendor-tree-root>}"
cd "$ROOT"

mapfile -t FILES < <(find etc/init -name '*.rc' -type f | sort)

echo "== file counts =="
printf 'rc files parsed      %s\n' "${#FILES[@]}"
printf 'define >=1 service   %s\n' "$(grep -l '^service' "${FILES[@]}" | wc -l)"
printf 'define 0 services    %s\n' "$(comm -23 <(printf '%s\n' "${FILES[@]}") <(grep -l '^service' "${FILES[@]}" | sort) | wc -l)"

echo
echo "== files that define no service (they only carry on/property triggers) =="
comm -23 <(printf '%s\n' "${FILES[@]}") <(grep -l '^service' "${FILES[@]}" | sort) | sed 's/^/  /'

echo
echo "== import statements and whether the target exists =="
grep -h '^import ' "${FILES[@]}" 2>/dev/null | awk '{print $2}' | sort -u | while read -r target; do
  rel=".${target#/vendor}"
  if [ -f "$rel" ]; then
    printf 'OK    %s\n' "$target"
  else
    printf 'MISS  %s\n' "$target"
  fi
done

echo
echo "== service declaration arithmetic =="
decls=$(grep -hE '^service[[:space:]]' "${FILES[@]}" | wc -l)
uniq=$(grep -hE '^service[[:space:]]' "${FILES[@]}" | awk '{print $2}' | sort -u | wc -l)
printf 'declarations         %s\n' "$decls"
printf 'unique names         %s\n' "$uniq"
printf 'duplicated names     %s\n' "$((decls - uniq))"
grep -hE '^service[[:space:]]' "${FILES[@]}" | awk '{print $2}' | sort | uniq -d | sed 's/^/  dup: /'
