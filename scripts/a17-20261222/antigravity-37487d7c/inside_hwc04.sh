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
echo "ACTION=hwc04 uid=$(id -u) START=$(date -u +%FT%TZ)"
( cd /work/vendor/lenovo/tb371fc/kernel; sha256sum --quiet -c /input/vendor-verified.sha256 )
verify() {
  sha256sum -c - <<'SHA'
220ae86713115e2139f379b717dfae7c7e70ab2532f9745cdfd3993c2f1cb1d8  external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp
7df71696a9dd01dad60fe9ca9f621b32e56b7fb68bc2c7b46e0f31188ddef648  external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp
0a87689cb7024824ad10a9074c29516d8b3e4cd6a48dd55570d2f81c947b344f  external/drm_hwcomposer/compositor/CompositionPlanner.h
691fcb0e3bffc8f251061bf7b920fbd3d99741075382cccc3bb5bff8e258d322  external/drm_hwcomposer/hwc/HwcDisplay.cpp
96a5d1703492151915514695a5d4201e3b2713a90ff989fdc9272a004337d416  external/drm_hwcomposer/hwc/HwcDisplayConfigs.cpp
e3be2a9f2d18a7fa00d9920f288e4d1ed5057c50c4bd6cc3fc8499d0323a133b  external/drm_hwcomposer/hwc/HwcDisplay.h
7d7c2cc1a408ad729dcc2c9c95eab446905ec0c39e4e39469d730fb36222cf57  external/drm_hwcomposer/hwc/HwcLayer.h
adad4c85d4d6707a39e803918baf2516252d73d737e9301ab959addc7ee2a5f6  external/drm_hwcomposer/hwc3/CommandResultWriter.h
8dcf09e39cf24f273c2462c77eff555948b7bd9fa3682e53854ec9229388917e  external/drm_hwcomposer/hwc3/ComposerClientUtils.cpp
2aabbff604b48a6d37cff27ab444d45f7daa617897211017005983a6daff5a1f  external/drm_hwcomposer/compositor/GenericCompositionPlanner.cpp
SHA
}
verify
applied_full=0; applied_02=0; applied_03=0; applied_04=0
restore() {
    rc=$?
    trap - EXIT
    cd /work
    if [ "$applied_04" = 1 ]; then (cd external/drm_hwcomposer; git apply --reverse /input/hwc04-internal-hdr-modes.patch); fi
    if [ "$applied_03" = 1 ]; then (cd external/drm_hwcomposer; git apply --reverse /input/hwc03-internal-hdr-caps.patch); fi
    if [ "$applied_02" = 1 ]; then (cd external/drm_hwcomposer; git apply --reverse /input/hwc02-mixed-hdr.patch); fi
    if [ "$applied_full" = 1 ]; then (cd external/drm_hwcomposer; git apply --reverse /input/hwc-full.patch); fi
    verify
    echo "RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT
(cd external/drm_hwcomposer; git apply --whitespace=error --check /input/hwc-full.patch; git apply /input/hwc-full.patch); applied_full=1
(cd external/drm_hwcomposer; git apply --whitespace=error --check /input/hwc02-mixed-hdr.patch; git apply /input/hwc02-mixed-hdr.patch); applied_02=1
(cd external/drm_hwcomposer; git apply --whitespace=error --check /input/hwc03-internal-hdr-caps.patch; git apply /input/hwc03-internal-hdr-caps.patch); applied_03=1
(cd external/drm_hwcomposer; git apply --whitespace=error --check /input/hwc04-internal-hdr-modes.patch; git apply /input/hwc04-internal-hdr-modes.patch); applied_04=1
target=out/soong/.intermediates/external/drm_hwcomposer/android.hardware.composer.hwc3-service.drm/android_vendor_arm64_armv8-a/android.hardware.composer.hwc3-service.drm
PATH=/work/prebuilts/jdk/jdk21/linux-x86/bin:/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d keepdepfile -d keeprsp -o usesphonyoutputs=yes -w dupbuild=warn -w missingdepfile=err -j4 -w missingoutfile=err "$target" -f out/combined-tb371fc.ninja
sha256sum "$target"
echo "FINISHED $(date -u +%FT%TZ)"
