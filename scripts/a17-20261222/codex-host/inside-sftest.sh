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
echo "ACTION=$1 uid=$(id -u) START=$(date -u +%FT%TZ)"
( cd /work/vendor/lenovo/tb371fc/kernel; sha256sum --quiet -c /input/vendor-verified.sha256 )
verify() {
  sha256sum -c - <<'SHA'
106b23aee1908476fbc10b3f3d0f552049c7d2f2f881f27b6a3345698dbfb003  frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp
27e4bb1b06e2e8c08f040f393aef7587304d72b2895e251f893ebb71d8a914fc  frameworks/native/services/surfaceflinger/CompositionEngine/src/RenderSurface.cpp
a0832474622b342c3504117b272edc7f1d97349d371cc4eb2067d29784520e87  frameworks/native/services/surfaceflinger/CompositionEngine/tests/RenderSurfaceTest.cpp
5f8b4a2f6cf17ae4b493f1db678e7c91d3c131262ceeef71694007149a908601  device/lenovo/tb371fc/device.mk
73dfdcb1e48e00d965cdedc995fc4df0641087d10e1e91f1d5face10bdf1092f  device/lenovo/tb371fc/tb371fc.mk
3fe69ffdfb3e7d883a1107f692496dfde45d2d655a2014bffd1f85f94b733d12  device/lenovo/tb371fc/fingerprint/Android.bp
d4c6e13603ea36bb6e1ed7c6432238d51a4166f2d5bdae0397240c94d89c85b1  hardware/libhardware/modules/fingerprint/Android.bp
733278b7347edbfbd9d408faae1c337928bdecbfb415053c8ae111e358589eae  external/mesa3d/src/freedreno/vulkan/tu_formats.cc
7f95265425e9a0dc62234be150c8c144be70d3f3c93a0300caf2d1952642ecff  external/mesa3d/src/freedreno/vulkan/tu_image.cc
621d3b84ce1bf8d375dd05a495b25fc56eeffca401e818c03ba6e912235b375d  external/mesa3d/src/freedreno/fdl/fd6_view.cc
0b1e10b9bb958896e116e7f2f6ff0aca52bb2f57e98681b12b2f5e3263e3b054  external/mesa3d/src/freedreno/fdl/fd6_format_table.c
SHA
}
verify
test ! -e out/target/product/tb371fc/vendor.img
test -e out/combined-tb371fc.ninja
grep -q '"vulkan.freedreno:64"' out/soong/soong.tb371fc.variables
restore() {
    rc=$?
    trap - EXIT
    cd /work
    if [ "$1" != base ]; then
        (cd frameworks/native; git apply --reverse /input/sf.patch)
    fi
    verify
    echo "RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
if [ "$1" != base ];then
    sha256sum /input/sf.patch
    (cd frameworks/native; git apply --whitespace=error --check /input/sf.patch; git apply /input/sf.patch)
fi
trap 'restore "$1"' EXIT
target=out/target/product/tb371fc/data/nativetest64/libcompositionengine_test/libcompositionengine_test
PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d keepdepfile -d keeprsp -o usesphonyoutputs=yes -w dupbuild=err -w missingdepfile=err -j4 -w missingoutfile=err "$target" -f out/combined-tb371fc.ninja
sha256sum "$target"
echo "FINISHED $(date -u +%FT%TZ)"
