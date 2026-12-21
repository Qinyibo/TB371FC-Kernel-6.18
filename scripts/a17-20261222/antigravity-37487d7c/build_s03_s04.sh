#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
H=/var/tmp/s03-s04-37487d7c
ROOT=/mnt/e/TB371FC-Repair-1219
SYS_OUT=$ROOT/live-1221-01a2965a-r6/sys-s03-s04
ST_PATCH=$ROOT/live-1221-01a2965a-r6/sys-hdr10p/st2094-40-system.patch
SF_PATCH=$ROOT/live-1221-01a2965a-r6/sf.patch
HWUI_PATCH=$ROOT/live-1221-fc-r5/perf/hwui-01-reset-reused-frame-info.patch
mkdir -p "$H" "$SYS_OUT"

exec 8>>"$U/.build-lock"
flock -n 8 || exit 41
exec 9>>"$U/graph.lock"
flock -n 9 || exit 42
for f in /proc/[0-9]*/comm; do
    if read -r c < "$f"; then
        case "$c" in ninja|make|clang*|soong_build|chroot|ld.lld|git|unshare|java|javac|kotlinc|nsjail) echo "busy $c"; exit 44;; esac
    fi
done

cp "$ST_PATCH" "$L/tmp/st2094-40.patch"
cp "$SF_PATCH" "$L/tmp/sf.patch"
cp "$HWUI_PATCH" "$L/tmp/hwui.patch"
chmod 644 "$L/tmp/st2094-40.patch" "$L/tmp/sf.patch" "$L/tmp/hwui.patch"

cat > /tmp/inside_s03_s04.sh <<'INNER'
#!/bin/bash
set -eu -o pipefail
umask 022
cd /work
export OUT_DIR=out LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
echo "START s03+s04 $(date -u +%FT%TZ)"

restore() {
    rc=$?
    trap - EXIT
    echo "RESTORING_TREES rc=$rc"
    git -C /work/frameworks/native checkout -- . 2>/dev/null || true
    rm -f /work/frameworks/native/libs/tonemap/include/tonemap/st2094_40.h
    git -C /work/frameworks/base checkout -- libs/hwui/FrameInfo.cpp libs/hwui/tests/unit/JankTrackerTests.cpp 2>/dev/null || true
    rm -f /tmp/wrap.ninja /tmp/st2094-40.patch /tmp/sf.patch /tmp/hwui.patch
    echo "TREES_RESTORED=1 RC=$rc"
    exit "$rc"
}
trap restore EXIT

cat > /tmp/wrap.ninja <<'EOF'
pool local_pool
  depth = 8
pool remote_pool
  depth = 8
pool highmem_pool
  depth = 2
pool midmem_pool
  depth = 4
subninja out/soong/build.tb371fc.ninja
EOF

# 1. Verify & apply st2094-40-system.patch + sf.patch (s03)
echo "=== APPLY s03: st2094-40 + sf.patch ==="
git -C /work apply --check -p5 /tmp/st2094-40.patch 2>/dev/null || patch --dry-run -p5 -d /work < /tmp/st2094-40.patch
# Use patch -p5 because diff header is /var/tmp/hdr10p_diff.*/new/frameworks/native/...
patch -p5 -d /work < /tmp/st2094-40.patch
git -C /work/frameworks/native apply /tmp/sf.patch
echo "S03_PATCHED_OK"

# Also check clean combined status
test -f /work/frameworks/native/libs/tonemap/include/tonemap/st2094_40.h
grep -q 'GpuVirtualDisplayId' /work/frameworks/native/services/surfaceflinger/CompositionEngine/src/RenderSurface.cpp

# Build s03 surfaceflinger
SF_TARGET=out/soong/.intermediates/frameworks/native/services/surfaceflinger/surfaceflinger/android_arm64_armv8-a/surfaceflinger
prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j10 -f /tmp/wrap.ninja "$SF_TARGET"
cp "$SF_TARGET" /tmp/s03_surfaceflinger
sha256sum /tmp/s03_surfaceflinger

# 2. Apply hwui-01-reset-reused-frame-info.patch & build s04 libhwui.so
echo "=== APPLY s04: hwui-01 ==="
git -C /work/frameworks/base apply /tmp/hwui.patch
grep -q 'std::fill(mFrameInfo.begin()' /work/frameworks/base/libs/hwui/FrameInfo.cpp
HWUI_TARGET=out/soong/.intermediates/frameworks/base/libs/hwui/libhwui/android_arm64_armv8-a_shared/libhwui.so
prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j10 -f /tmp/wrap.ninja "$HWUI_TARGET"
cp "$HWUI_TARGET" /tmp/s04_libhwui.so
sha256sum /tmp/s04_libhwui.so

# Check if RenderSurfaceTest / CompositionEngine test binary exists in ninja
CE_TEST=out/soong/.intermediates/frameworks/native/services/surfaceflinger/CompositionEngine/tests/libcompositionengine_test/android_arm64_armv8-a/libcompositionengine_test
if prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j10 -f /tmp/wrap.ninja -n "$CE_TEST" >/dev/null 2>&1; then
  echo "CE_TEST_FOUND=1"
else
  echo "CE_TEST_FOUND=0"
fi
echo "ALL_BUILDS_OK $(date -u +%FT%TZ)"
INNER

PARENT=$(readlink /proc/self/ns/mnt)
export U L H PARENT
rc=0
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
    mount --bind "$L" "$L"
    mount -t proc -o nosuid,nodev,noexec proc "$L/proc"
    exec < /tmp/inside_s03_s04.sh
    cd "$L"
    pivot_root . mnt
    cd /
    /bin/umount -l /mnt
    exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=<WSL_USER_HOME> LANG=C.UTF-8 LC_ALL=C.UTF-8 USER=ui47 LOGNAME=ui47 \
      /usr/sbin/chroot --userspec=1000:1000 --groups=1000 / /usr/bin/setpriv --no-new-privs /bin/bash -s
' > "$H/build.log" 2>&1 || rc=$?
tail -n 60 "$H/build.log"
cp "$H/build.log" "$SYS_OUT/build.log"
rm -f /tmp/inside_s03_s04.sh "$L/tmp/st2094-40.patch" "$L/tmp/sf.patch" "$L/tmp/hwui.patch"
test "$rc" = 0 || exit "$rc"

cp "$L/tmp/s03_surfaceflinger" "$SYS_OUT/surfaceflinger"
cp "$L/tmp/s04_libhwui.so" "$SYS_OUT/libhwui.so"
rm -f "$L/tmp/s03_surfaceflinger" "$L/tmp/s04_libhwui.so"
sha256sum "$SYS_OUT/surfaceflinger" "$SYS_OUT/libhwui.so" > "$SYS_OUT/BIN.SHA256SUMS"
cat "$SYS_OUT/BIN.SHA256SUMS"

echo "=== ABI & 16 KiB ALIGNMENT CHECK VS STOCK MEDIA32 & s02 ==="
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/abi34.XXXXXX)
trap 'cd /; umount "$TMP/sys" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/sys"
mount -t erofs -o loop,ro,nodev,nosuid,noexec /mnt/e/TB371FC-Recovered-20261217/system_a.img "$TMP/sys"

chk_elf() {
    label=$1; old=$2; new=$3
    echo "--- $label ---"
    readelf -d "$old" | grep NEEDED | awk '{print $5}' | sort > "$TMP/on"
    readelf -d "$new" | grep NEEDED | awk '{print $5}' | sort > "$TMP/nn"
    diff -u "$TMP/on" "$TMP/nn" && echo "$label: NEEDED_IDENTICAL"
    readelf --dyn-syms -W "$old" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/ou"
    readelf --dyn-syms -W "$new" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/nu"
    echo "$label: OLD_UND=$(wc -l < "$TMP/ou") NEW_UND=$(wc -l < "$TMP/nu")"
    diff -u "$TMP/ou" "$TMP/nu" && echo "$label: UND_IDENTICAL" || true
    readelf -lW "$new" | grep LOAD
}
chk_elf SF_S03 "$ROOT/live-1221-01a2965a-r6/sys-hdr10p/surfaceflinger" "$SYS_OUT/surfaceflinger"
chk_elf HWUI_S04 "$TMP/sys/system/lib64/libhwui.so" "$SYS_OUT/libhwui.so"
echo "S03_S04_BUILD_AND_ABI_DONE"
