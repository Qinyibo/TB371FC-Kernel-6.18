#!/bin/bash
set -eu -o pipefail
umask 022
test "$(id -u)" = 1000
test "$(awk '/^CapEff:/{print $2}' /proc/self/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/self/status)" = 1
test ! -w /input
cd /work
export LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
echo "ACTION=v08-jdsp-ninja uid=$(id -u) START=$(date -u +%FT%TZ)"
DEST=/work/hardware/interfaces/audio/aidl/default/jamesdsp
test ! -e "$DEST"
restore() {
    rc=$?
    trap - EXIT
    rm -rf "$DEST"
    echo "RESTORED_JDSP=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT
cp -r /input/jamesdsp "$DEST"
rm -f "$DEST/Android.mk" "$DEST/Application.mk"
find "$DEST" -type f \( -name '*.c' -o -name '*.cpp' -o -name '*.h' -o -name 'Android.bp' \) -exec sed -i 's/\r$//' {} +
cat > /tmp/jdsp_wrap.ninja <<'EOF'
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
TARGET=out/soong/.intermediates/hardware/interfaces/audio/aidl/default/jamesdsp/libjamesdspaidl/android_vendor_arm64_armv8-a_shared/libjamesdspaidl.so
prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j8 -f /tmp/jdsp_wrap.ninja "$TARGET"
rm -f /tmp/jdsp_wrap.ninja
ls -la "$TARGET"
sha256sum "$TARGET"
echo "FINISHED $(date -u +%FT%TZ)"
