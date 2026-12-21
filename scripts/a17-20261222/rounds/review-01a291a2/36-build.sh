#!/bin/sh
set -eu
set -o pipefail
export LC_ALL=C ARCH=arm64 LLVM=1
export PATH=/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026"
export KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
cd /build
test "$(pahole --version)" = v1.22
clang --version | grep 'r596125'
sha256sum -c live.sha256
mkdir -p out
cp live.config out/.config
build() {
 make -C /build/src -s -j12 O=/build/out ARCH=arm64 LLVM=1 HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld "KCFLAGS=-Werror -fdebug-prefix-map=/build/=/tb371fc/" "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" "PAHOLE_FLAGS=--btf_gen_floats -j1" "$@"
}
cmp out/.config live.config
build drivers/gpu/drm/msm/dp/dp_ctrl.o drivers/gpu/drm/msm/dp/dp_display.o
sha256sum out/drivers/gpu/drm/msm/dp/dp_ctrl.o out/drivers/gpu/drm/msm/dp/dp_display.o
