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
f435e8125f3c0fce867eef59f9a840ff459c6bdb47da102d1af164618bcfe0aa  external/mesa3d/src/compiler/isaspec/isa.py
bf03953e36d83859b65a8fc5ef48672ae0512cd0deb35c2c897ff1421784b61d  external/mesa3d/src/freedreno/vulkan/Android.bp
aff9c2398ec74a2bdc021567c305759ed4454f3e179a05ec0d69a124a4fc24d4  external/mesa3d/src/util/Android.bp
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
delta=/input/tu03.patch
if [ "$1" = order ];then delta=/input/isa-order.patch;fi
restore() {
    rc=$?
    trap - EXIT
    cd /work
    if [ "$1" != base ]; then
        (cd external/mesa3d; git apply --reverse "$delta")
    fi
    verify
    echo "RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
if [ "$1" != base ];then
    sha256sum "$delta"
    (cd external/mesa3d; git apply --whitespace=error --check "$delta"; git apply "$delta")
fi
trap 'restore "$1"' EXIT
target=out/target/product/tb371fc/vendor/lib64/hw/vulkan.freedreno.so
PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d keepdepfile -d keeprsp -o usesphonyoutputs=yes -w dupbuild=err -w missingdepfile=err -j4 -w missingoutfile=err "$target" -f out/combined-tb371fc.ninja
sha256sum "$target"
host=out/soong/.intermediates/external/mesa3d/src/compiler/isaspec/encode_py_binary/linux_glibc_x86_64/encode_py_binary
gen=out/soong/.intermediates/external/mesa3d/src/freedreno/isa/encode.h/gen/src/freedreno/isa/encode.h
src=external/mesa3d/src/freedreno/isa/ir3.xml
d=$(mktemp -d /tmp/r6-ordered.XXXXXX)
sha256sum "$gen"
for n in 1 2 3 4 5;do
   "$host" --xml "$src" --out-h "$d/$n.h"
   sha256sum "$d/$n.h"
   cmp "$gen" "$d/$n.h"
done
echo ORDERED_HEADERS_MATCH

echo "FINISHED $(date -u +%FT%TZ)"
