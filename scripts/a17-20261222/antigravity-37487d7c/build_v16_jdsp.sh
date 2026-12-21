#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
H=/var/tmp/v16-jdsp-37487d7c
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/jdsp-v16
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
cp -r "$S/jdsp-src/aosp-ready" "$H/in/jamesdsp"
cp "$S/jdsp-v16-postproc.patch" "$H/in/"
chmod -R a+rX "$H/in"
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
    exec < "$S/inside_v16_jdsp.sh"
    cd "$L"
    pivot_root . mnt
    cd /
    /bin/umount -l /mnt
    test -z "$(ls -A /mnt)"
    test -d /work/build/soong
    exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=<WSL_USER_HOME> LANG=C.UTF-8 LC_ALL=C.UTF-8 USER=ui47 LOGNAME=ui47 \
      /usr/sbin/chroot --userspec=1000:1000 --groups=1000 / /usr/bin/setpriv --no-new-privs /bin/bash -s
' > "$H/build.log" 2>&1 || rc=$?
tail -45 "$H/build.log"
cp "$H/build.log" "$OUT/build.log"
test "$rc" = 0 || exit "$rc"
SO="$L/work/out/soong/.intermediates/hardware/interfaces/audio/aidl/default/jamesdsp/libjamesdspaidl/android_vendor_arm64_armv8-a_shared/libjamesdspaidl.so"
test -f "$SO" || SO="$L/work/out/target/product/tb371fc/vendor/lib64/soundfx/libjamesdspaidl.so"
cp "$SO" "$OUT/libjamesdspaidl.so"
sha256sum "$OUT/libjamesdspaidl.so" | tee "$OUT/SHA256SUMS"
echo V16_JDSP_BUILT
