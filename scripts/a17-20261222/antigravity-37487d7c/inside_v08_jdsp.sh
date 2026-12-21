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
export BUILD_DATETIME=1796885727 GOMAXPROCS=4
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
echo "ACTION=v08-jdsp uid=$(id -u) START=$(date -u +%FT%TZ)"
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
# Strip CRLF from text sources to keep clang/soong happy
find "$DEST" -type f \( -name '*.c' -o -name '*.cpp' -o -name '*.h' -o -name 'Android.bp' \) -exec sed -i 's/\r$//' {} +
build/soong/soong_ui.bash --make-mode -j8 --force-low-j libjamesdspaidl signapk
ls -la out/target/product/tb371fc/vendor/lib64/soundfx/libjamesdspaidl.so
sha256sum out/target/product/tb371fc/vendor/lib64/soundfx/libjamesdspaidl.so
echo "FINISHED $(date -u +%FT%TZ)"
