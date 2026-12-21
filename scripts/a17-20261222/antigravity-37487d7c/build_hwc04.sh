#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
H=/var/tmp/hwc04-37487d7c
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work
E=/mnt/e/TB371FC-Repair-1219/live-01a293b9-r4/shade47/native-build
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hwc04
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
cp "$E/vendor-verified.sha256" "$W/hwc-full.patch" "$S/hwc02-mixed-hdr.patch" "$S/hwc03-internal-hdr-caps.patch" "$S/hwc04-internal-hdr-modes.patch" "$H/in/"
chmod 644 "$H/in/"*
PARENT=$(readlink /proc/self/ns/mnt)
export U L H W E S PARENT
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
    exec < "$S/inside_hwc04.sh"
    cd "$L"
    pivot_root . mnt
    cd /
    /bin/umount -l /mnt
    test -z "$(ls -A /mnt)"
    test -d /work/build/soong
    exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=<WSL_USER_HOME> LANG=C.UTF-8 LC_ALL=C.UTF-8 USER=ui47 LOGNAME=ui47 \
      /usr/sbin/chroot --userspec=1000:1000 --groups=1000 / /usr/bin/setpriv --no-new-privs /bin/bash -s
' > "$H/build.log" 2>&1 || rc=$?
tail -30 "$H/build.log"
cp "$H/build.log" "$OUT/build.log"
test "$rc" = 0 || exit "$rc"
cp "$L/work/out/soong/.intermediates/external/drm_hwcomposer/android.hardware.composer.hwc3-service.drm/android_vendor_arm64_armv8-a/android.hardware.composer.hwc3-service.drm" "$OUT/composer.hwc04"
sha256sum "$OUT/composer.hwc04" | tee "$OUT/SHA256SUMS"
echo HWC04_BUILT
