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
220ae86713115e2139f379b717dfae7c7e70ab2532f9745cdfd3993c2f1cb1d8  external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp
7df71696a9dd01dad60fe9ca9f621b32e56b7fb68bc2c7b46e0f31188ddef648  external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp
0a87689cb7024824ad10a9074c29516d8b3e4cd6a48dd55570d2f81c947b344f  external/drm_hwcomposer/compositor/CompositionPlanner.h
52b31dd5638cee1e29c881d988fa1750211c0eb34cc37be10ae098c4a423a0a4  /input/hwc-original.patch
691fcb0e3bffc8f251061bf7b920fbd3d99741075382cccc3bb5bff8e258d322  external/drm_hwcomposer/hwc/HwcDisplay.cpp
e3be2a9f2d18a7fa00d9920f288e4d1ed5057c50c4bd6cc3fc8499d0323a133b  external/drm_hwcomposer/hwc/HwcDisplay.h
7d7c2cc1a408ad729dcc2c9c95eab446905ec0c39e4e39469d730fb36222cf57  external/drm_hwcomposer/hwc/HwcLayer.h
adad4c85d4d6707a39e803918baf2516252d73d737e9301ab959addc7ee2a5f6  external/drm_hwcomposer/hwc3/CommandResultWriter.h
8dcf09e39cf24f273c2462c77eff555948b7bd9fa3682e53854ec9229388917e  external/drm_hwcomposer/hwc3/ComposerClientUtils.cpp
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
delta=/input/hwc-original.patch
if [ "$1" = target ];then delta=/input/hwc-full.patch;fi
restore() {
    rc=$?
    trap - EXIT
    cd /work
    if [ "$1" != clean ]; then
        (cd external/drm_hwcomposer; git apply --reverse "$delta")
    fi
    verify
    echo "RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
if [ "$1" != clean ];then
    sha256sum "$delta"
    (cd external/drm_hwcomposer; git apply --whitespace=error --check "$delta"; git apply "$delta")
fi
trap 'restore "$1"' EXIT
target=out/target/product/tb371fc/vendor/bin/hw/android.hardware.composer.hwc3-service.drm
PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d keepdepfile -d keeprsp -o usesphonyoutputs=yes -w dupbuild=err -w missingdepfile=err -j4 -w missingoutfile=err "$target" -f out/combined-tb371fc.ninja
sha256sum "$target"
echo "FINISHED $(date -u +%FT%TZ)"
