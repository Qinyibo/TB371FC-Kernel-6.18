#!/bin/bash
# Inventory the vendor seccomp policy directory and cross-check it against the
# services that define a seccomp policy reference. Read-only.
set -euo pipefail
ROOT="${1:?usage: seccomp-audit.sh <vendor-tree-root>}"
cd "$ROOT"

echo "== /vendor/etc/seccomp_policy =="
if [ -d etc/seccomp_policy ]; then
  echo "count: $(ls etc/seccomp_policy | wc -l)"
  ls etc/seccomp_policy | sort
else
  echo "ABSENT"
fi

echo
echo "== policy files referenced from init rc (seccomp_policy keyword) =="
grep -rhE '^[[:space:]]*(seccomp_policy|critical|updatable)' etc/init etc/init/hw 2>/dev/null | sed 's/^[[:space:]]*//' | sort -u || true

echo
echo "== services and their rc file =="
for s in vendor.audio-hal vendor.light-qti vendor.hwcomposer-3 vendor.graphics.allocator \
         vendor.power health-hal-2-1 vendor.qti.vibrator qspmhal vendor.dspservice \
         sxrd qvrd_vndr wfdhdcphalservice vendor.keymint-default vendor.boot-hal-1-1 \
         vndservicemanager vendor.memtrack-hal-1-0 vendor.atrace-hal-1-0; do
  f=$(grep -rl --include='*.rc' "^service ${s} " etc/init etc/init/hw 2>/dev/null | head -1)
  printf '%-32s %s\n' "$s" "${f:-NOT-FOUND}"
done
