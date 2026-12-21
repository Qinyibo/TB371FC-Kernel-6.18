#!/bin/sh
set -eu
set -o pipefail
export HOME=/root LC_ALL=C ARCH=arm64 LLVM=1 PKG_CONFIG_PATH=/opt/cert/pkg
export PATH=/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026"
export KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
cd /build
test "$(pahole --version)" = v1.22
clang --version | grep 'r596125'
sha256sum -c live.sha256
build() {
 make -C /build/src -j12 O=/build/out ARCH=arm64 LLVM=1 HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld "KCFLAGS=-Werror -fdebug-prefix-map=/build/=/tb371fc/" "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" "PAHOLE_FLAGS=--btf_gen_floats -j1" "$@"
}
if [ ! -e out/.config ]; then
 mkdir -p out
 cp defconfig out/.config
 build olddefconfig
fi
diff -U0 live.config out/.config
echo CONFIG_MATCH
test -s source.current || python3 -B source-id.py src > source.tmp && { test -s source.current || mv source.tmp source.current; }
cat source.current
build Image.gz modules
cmp live.config out/.config
sha256sum out/Module.symvers out/.config out/arch/arm64/boot/Image out/drivers/usb/typec/tcpm/tcpm.ko out/drivers/usb/typec/tcpm/qcom/qcom_pmic_tcpm.ko
