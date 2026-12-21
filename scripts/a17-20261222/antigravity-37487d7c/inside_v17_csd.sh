#!/bin/bash
set -eu -o pipefail
umask 022
test "$(id -u)" = 1000
test "$(awk '/^CapEff:/{print $2}' /proc/self/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/self/status)" = 1
test ! -w /input
cd /work
export LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
echo "ACTION=v17-v4l2-csd uid=$(id -u) START=$(date -u +%FT%TZ)"
V=/work/external/v4l2_codec2
H_FILE="$V/components/include/v4l2_codec2/components/DecodeComponent.h"
C_FILE="$V/components/DecodeComponent.cpp"
cp -a "$H_FILE" /tmp/DecodeComponent.h.orig
cp -a "$C_FILE" /tmp/DecodeComponent.cpp.orig
restore() {
    rc=$?
    trap - EXIT
    cp -a /tmp/DecodeComponent.h.orig "$H_FILE"
    cp -a /tmp/DecodeComponent.cpp.orig "$C_FILE"
    rm -f /tmp/DecodeComponent.h.orig /tmp/DecodeComponent.cpp.orig /tmp/v17_wrap.ninja
    echo "RESTORED_V4L2=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT
python3 /input/patch_v17_csd.py "$V"
diff -u /tmp/DecodeComponent.h.orig "$H_FILE" > /tmp/v17-csd.patch || true
diff -u /tmp/DecodeComponent.cpp.orig "$C_FILE" >> /tmp/v17-csd.patch || true
cat > /tmp/v17_wrap.ninja <<'EOF'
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
T1=out/soong/.intermediates/external/v4l2_codec2/components/libv4l2_codec2_components/android_vendor_arm64_armv8-a_shared/libv4l2_codec2_components.so
T2=out/soong/.intermediates/external/v4l2_codec2/v4l2/libv4l2_codec2_v4l2/android_vendor_arm64_armv8-a_shared/libv4l2_codec2_v4l2.so
prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j8 -f /tmp/v17_wrap.ninja "$T1" "$T2"
ls -la "$T1" "$T2"
sha256sum "$T1" "$T2"
echo "FINISHED $(date -u +%FT%TZ)"
