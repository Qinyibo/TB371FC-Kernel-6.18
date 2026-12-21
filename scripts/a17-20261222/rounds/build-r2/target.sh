#!/bin/sh
set -eu
set -o pipefail
export HOME=/root LC_ALL=C ARCH=arm64 LLVM=1 PKG_CONFIG_PATH=/opt/cert/pkg
export PATH=/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026"
export KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
cd /build
cmp out/.config live.config
test "$(pahole --version)" = v1.22
clang --version | grep 'r596125'
test -s out/Module.symvers
test -s out/vmlinux
exec 9>.compile-lock
flock -n 9
for name in "$@"; do
 case "$name" in base*|change*|pd*|pps*) ;; *) exit 9;; esac
 test -d "/build/$name"
 prefix="-fdebug-prefix-map=/build/=/tb371fc/ -fdebug-prefix-map=/build/$name=/tb371fc/module -fmacro-prefix-map=/build/$name/="
 make -C /build/src -j12 O=/build/out M="/build/$name" ARCH=arm64 LLVM=1 HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld "KCFLAGS=-Werror $prefix" "KAFLAGS=$prefix" "CC_COMPAT=clang --target=arm-linux-gnueabi $prefix" "PAHOLE_FLAGS=--btf_gen_floats -j1" modules > "$name.klog" 2>&1 || { tail -15 "$name.klog"; exit 2; }
 for f in "$name"/*.ko; do
  llvm-strip --strip-debug -o "$f.staged" "$f"
  llvm-readelf -h "$f.staged" | grep AArch64
  sha256sum "$f" "$f.staged"
 done
done
