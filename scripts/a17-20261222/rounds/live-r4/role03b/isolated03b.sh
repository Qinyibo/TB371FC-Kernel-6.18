#!/bin/sh
set -eu
export PATH=/bin:/usr/bin:/sbin:/usr/sbin
export PARENT_MNT=$(readlink /proc/self/ns/mnt)
test -n "$PARENT_MNT"
l="$H/ns-build.log"
test ! -e "$l"
rc=0
unshare -m --propagation private --pid --fork --kill-child /bin/sh "$W/build03b-ns.sh" > "$l" 2>&1 || rc=$?
tail -12 "$l"
test "$rc" -eq 0 || exit "$rc"
d=$(sed -n 's/^GRAPH=//p' "$l")
case "$d" in "$H"/graph.??????) ;; *) exit 77;; esac
test -z "$(ls -A "$d/root")"
for p in /proc/[0-9]*/mountinfo; do if grep -Fq "$d/" "$p" 2>/dev/null; then echo "mount leak $p"; exit 71; fi;done
grep -q '^EXACT_BASE_OK$' "$l"
grep -q '^CANDIDATE_OK$' "$l"
grep -q '^GRAPH_COMPLETE$' "$l"
cmp "$d/new.ko" "$H/graph.ckrdd3/new.ko"
(cd "$N/build" && sha256sum -c pre-attach/current.sha256)
echo "BUILD_RC=0, private mounts gone, original hashes and independently repeated module verified"
