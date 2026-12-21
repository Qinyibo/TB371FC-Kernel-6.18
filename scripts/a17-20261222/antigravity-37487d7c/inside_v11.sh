#!/bin/bash
set -eu -o pipefail
umask 022
test "$(id -u)" = 1000
cd /work
export TARGET_PRODUCT=tb371fc TARGET_RELEASE=trunk_staging TARGET_BUILD_VARIANT=userdebug
export OUT_DIR=out BUILD_NUMBER=eng LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
export BUILD_DATETIME=1796885727 GOMAXPROCS=4 SOONG_NINJA=ninja
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
echo "ACTION=v11 START=$(date -u +%FT%TZ)"

FILES="
external/v4l2_codec2/components/DecodeComponent.cpp
external/v4l2_codec2/components/DecodeInterface.cpp
external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h
external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeComponent.h
external/v4l2_codec2/common/include/v4l2_codec2/common/HEVCNalParser.h
external/v4l2_codec2/common/include/v4l2_codec2/common/EncodeHelpers.h
external/v4l2_codec2/common/EncodeHelpers.cpp
external/v4l2_codec2/components/include/v4l2_codec2/components/EncodeInterface.h
external/v4l2_codec2/components/EncodeInterface.cpp
external/v4l2_codec2/components/EncodeComponent.cpp
external/v4l2_codec2/v4l2/include/v4l2_codec2/v4l2/V4L2ComponentCommon.h
external/v4l2_codec2/v4l2/V4L2ComponentCommon.cpp
external/v4l2_codec2/v4l2/V4L2ComponentStore.cpp
external/v4l2_codec2/v4l2/include/v4l2_codec2/v4l2/V4L2Device.h
external/v4l2_codec2/v4l2/V4L2Device.cpp
external/v4l2_codec2/v4l2/include/v4l2_codec2/v4l2/V4L2Encoder.h
external/v4l2_codec2/v4l2/V4L2Encoder.cpp
external/v4l2_codec2/v4l2/V4L2EncodeComponent.cpp
"
rm -rf /tmp/v11_orig && mkdir -p /tmp/v11_orig
for f in $FILES; do
  mkdir -p "/tmp/v11_orig/$(dirname "$f")"
  cp -p "$f" "/tmp/v11_orig/$f"
done

restore() {
    rc=$?
    trap - EXIT
    cd /work
    for f in $FILES; do
      if [ -f "/tmp/v11_orig/$f" ]; then
        cp -p "/tmp/v11_orig/$f" "$f"
      fi
    done
    rm -rf /tmp/v11_orig
    echo "V11_RESTORED=1 RC=$rc"
    exit "$rc"
}
trap restore EXIT

# Keep V06b HDR10+ decoder metadata passthrough!
python3 /input/patch_v06.py
# Add #19 native c2.v4l2.hevc.encoder + #20 safe teardown
python3 /input/patch_v11.py

: > /tmp/v11-hevc-enc-and-v20.patch
for f in $FILES; do
  diff -u "/tmp/v11_orig/$f" "$f" >> /tmp/v11-hevc-enc-and-v20.patch || true
done

cat > /tmp/v11_wrap.ninja <<'EOF'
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
t0=out/soong/.intermediates/external/v4l2_codec2/common/libv4l2_codec2_common/android_vendor_arm64_armv8-a_shared/libv4l2_codec2_common.so
t1=out/soong/.intermediates/external/v4l2_codec2/components/libv4l2_codec2_components/android_vendor_arm64_armv8-a_shared/libv4l2_codec2_components.so
t2=out/soong/.intermediates/external/v4l2_codec2/v4l2/libv4l2_codec2_v4l2/android_vendor_arm64_armv8-a_shared/libv4l2_codec2_v4l2.so
prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j10 -f /tmp/v11_wrap.ninja "$t0" "$t1" "$t2"
rm -f /tmp/v11_wrap.ninja
cp "$t0" /tmp/libv4l2_codec2_common.so
cp "$t1" /tmp/libv4l2_codec2_components.so
cp "$t2" /tmp/libv4l2_codec2_v4l2.so
sha256sum "$t0" "$t1" "$t2"
echo "V11_BUILD_OK $(date -u +%FT%TZ)"