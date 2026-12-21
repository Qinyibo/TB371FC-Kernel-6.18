#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
H=/var/tmp/sys-hdr10p-37487d7c
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p
mkdir -p "$H" "$OUT"
exec 8>>"$U/.build-lock"
flock -n 8 || exit 41
exec 9>>"$U/graph.lock"
flock -n 9 || exit 42
for f in /proc/[0-9]*/comm; do
    if read -r c < "$f"; then
        case "$c" in ninja|make|clang*|soong_build|chroot|ld.lld|git|unshare|java|javac|kotlinc|nsjail) echo "busy $c"; exit 44;; esac
    fi
done
rm -rf "$H/in"
mkdir -m755 "$H/in"
tr -d '\r' < "$S/patch_sys_hdr10p.py" > "$H/in/patch_sys_hdr10p.py"
tr -d '\r' < "$S/st2094_40_dev/st2094_40.h" > "$H/in/st2094_40.h"
chmod -R a+rX "$H/in"

# Save clean unified diff before restoring (actually capture diff inside chroot? Even simpler: keep orig snapshot inside /var/tmp)
PARENT=$(readlink /proc/self/ns/mnt)
export U L H S PARENT
rc=0
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
    test "$(readlink /proc/self/ns/mnt)" != "$PARENT"
    test "$$" -eq 1
    test ! -L "$L/mnt"
    test -z "$(ls -A "$L/mnt")"
    mount --bind "$L" "$L"
    mount --bind "$H/in" "$L/input"
    mount -o remount,bind,ro,nosuid,nodev,noexec "$L/input"
    mount -t proc -o nosuid,nodev,noexec proc "$L/proc"
    exec < /tmp/inside_sys_hdr10p.sh
    cd "$L"
    pivot_root . mnt
    cd /
    /bin/umount -l /mnt
    test -z "$(ls -A /mnt)"
    test -d /work/build/soong
    exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=<WSL_USER_HOME> LANG=C.UTF-8 LC_ALL=C.UTF-8 USER=ui47 LOGNAME=ui47 \
      /usr/sbin/chroot --userspec=1000:1000 --groups=1000 / /usr/bin/setpriv --no-new-privs /bin/bash -s
' > "$H/build.log" 2>&1 || rc=$?
tail -60 "$H/build.log"
cp "$H/build.log" "$OUT/build.log"
test "$rc" = 0 || exit "$rc"
SF_BUILT="$L/work/out/soong/.intermediates/frameworks/native/services/surfaceflinger/surfaceflinger/android_arm64_armv8-a/surfaceflinger"
cp "$SF_BUILT" "$OUT/surfaceflinger"
sha256sum "$OUT/surfaceflinger" | tee "$OUT/SHA256SUMS"
TEST_BUILT="$L/work/out/soong/.intermediates/frameworks/native/libs/tonemap/tests/libtonemap_test/android_arm64_armv8-a/libtonemap_test"
if [ -f "$TEST_BUILT" ]; then
    cp "$TEST_BUILT" "$OUT/libtonemap_test"
    sha256sum "$OUT/libtonemap_test" >> "$OUT/SHA256SUMS"
fi
echo SYS_HDR10P_BUILT
