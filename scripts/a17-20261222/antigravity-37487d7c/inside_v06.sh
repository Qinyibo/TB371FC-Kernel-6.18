#!/bin/bash
set -eu -o pipefail
umask 022
test "$(id -u)" = 1000
test "$(awk '/^CapEff:/{print $2}' /proc/self/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/self/status)" = 1
test ! -w /input
cd /work
export TARGET_PRODUCT=tb371fc TARGET_RELEASE=trunk_staging TARGET_BUILD_VARIANT=userdebug
export OUT_DIR=out BUILD_NUMBER=eng LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
export BUILD_DATETIME=1796885727 GOMAXPROCS=4 SOONG_NINJA=ninja
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
echo "ACTION=v06 uid=$(id -u) START=$(date -u +%FT%TZ)"
FILES="
external/v4l2_codec2/components/DecodeComponent.cpp
external/v4l2_codec2/components/DecodeInterface.cpp
external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h
external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeComponent.h
"
verify_orig() {
  sha256sum -c - <<'SHA'
2e23d7b8d6d30a8505c7a2bf0130cee24aedc4388acd6d450fba5725ed54d014  external/v4l2_codec2/components/DecodeComponent.cpp
9972d810b062ca8177a9239f3fceaa251ba5cee015e66b21259546ef9fde6fdc  external/v4l2_codec2/components/DecodeInterface.cpp
5f6be8a340f99023a3d86f0c5df736744dca78672ed2fd8c79605133439bdfb8  external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h
SHA
}
if ! verify_orig >/dev/null 2>&1; then
  echo "Reverting prior uncleaned patch_v06..."
  python3 /input/patch_v06.py --reverse
fi
verify_orig
rm -rf /tmp/v06_orig && mkdir -p /tmp/v06_orig
for f in $FILES; do
  mkdir -p "/tmp/v06_orig/$(dirname "$f")"
  cp -p "$f" "/tmp/v06_orig/$f"
done
test -e out/combined-tb371fc.ninja
restore() {
    rc=$?
    trap - EXIT
    cd /work
    for f in $FILES; do
      if [ -f "/tmp/v06_orig/$f" ]; then
        cp -p "/tmp/v06_orig/$f" "$f"
      fi
    done
    verify_orig
    echo "RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT
python3 /input/patch_v06.py
: > /tmp/hdr10p-v4l2-codec2.patch
for f in $FILES; do
  diff -u "/tmp/v06_orig/$f" "$f" >> /tmp/hdr10p-v4l2-codec2.patch || true
done
test -s /tmp/hdr10p-v4l2-codec2.patch
target=out/target/product/tb371fc/vendor/lib64/libv4l2_codec2_components.so
PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d keepdepfile -d keeprsp -o usesphonyoutputs=yes -w dupbuild=err -w missingdepfile=err -j4 -w missingoutfile=err "$target" -f out/combined-tb371fc.ninja
sha256sum "$target"
echo "FINISHED $(date -u +%FT%TZ)"
