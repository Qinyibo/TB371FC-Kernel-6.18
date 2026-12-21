#!/bin/sh
set -eu
set -o pipefail
export HOME=/root LC_ALL=C ARCH=arm64 LLVM=1 PKG_CONFIG_PATH=/opt/cert/pkg
export PATH=/opt/host-check:/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026"
export KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
cd /build
DPU=drivers/gpu/drm/msm/disp/dpu1
TCP=drivers/usb/typec/tcpm/tcpm
case "$1" in control|ab30|reverse|repeat) ;;*)exit 4;;esac
test "$(pahole --version)" = v1.22
clang --version |grep r596125
test "$(cat out/include/config/kernel.release)" = '6.18.65-tb371fc-android16-firststage'
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config'|sha256sum -c -
grep -x 'CONFIG_DRM_MSM=y' out/.config
grep -x 'CONFIG_DRM_MSM_DPU=y' out/.config
build() {
    make -C /build/src -j12 O=/build/out ARCH=arm64 LLVM=1 \
        HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld \
        "KCFLAGS=-Werror -fdebug-prefix-map=/build/=/tb371fc/" \
        "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" \
        "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" \
        "PAHOLE_FLAGS=--btf_gen_floats -j1" "$@"
}
if [ "$1" = control ]; then
    touch "src/$DPU/dpu_crtc.c" "src/$DPU/dpu_rm.c" "src/$DPU/dpu_hw_dspp.c" "src/$DPU/dpu_hw_catalog.c" "src/$DPU/dpu_hw_ctl.c"
    build "$TCP.o"
fi
build "$DPU/dpu_crtc.o" "$DPU/dpu_hw_dspp.o" "$DPU/dpu_rm.o" "$DPU/dpu_hw_ctl.o" "$DPU/dpu_hw_catalog.o"
build Image.gz modules
llvm-strip --strip-debug -o "/build/$1-tcpm.ko" "out/$TCP.ko"
echo "7dfb028088f8787a8ceb2390f3da3f20485efb68a2ca43a7ec878c56b39a317b  $1-tcpm.ko"|sha256sum -c -
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers'|sha256sum -c -
llvm-readelf -n "/build/$1-tcpm.ko"|grep '480161bf5934e429c36a32caeffb575abcfb5a4a'
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > "/build/$1-kernel-id"
sha256sum out/arch/arm64/boot/Image.gz out/arch/arm64/boot/Image out/vmlinux out/Module.symvers out/.config "out/$DPU/dpu_encoder.o" "out/$DPU/dpu_hw_pingpong.o" "out/$DPU/dpu_hw_catalog.o" "/build/$1-tcpm.ko"
llvm-objdump -s -j .rodata "out/$DPU/dpu_hw_catalog.o" > "/build/$1-catalog.txt"
echo "BUILT_$1"
