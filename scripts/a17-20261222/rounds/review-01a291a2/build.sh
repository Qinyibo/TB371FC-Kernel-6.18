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
build olddefconfig
sha256sum out/.config
diff -U0 live.config out/.config
echo CONFIG_EXACT
d=drivers/usb/typec/tcpm
q=$d/qcom
for variant in "$@"; do
 case "$variant" in board|rp|pd) ;; *) exit 2;; esac
 echo "BEGIN $variant"
 cp "$variant"/qcom/* "src/$q/"
 cp "$variant/tcpm.c" "src/$d/"
 build "$q/qcom_pmic_typec_port.o" "$q/qcom_pmic_typec_pdphy.o" "$q/qcom_pmic_typec.o" "$q/qcom_pmic_typec_pdphy_stub.o" "$d/tcpm.o" drivers/usb/typec/mux/ps5169.o drivers/video/backlight/tb371fc-ktz8866.o
 ld.lld -r -o "$variant/pmic.o" out/$q/qcom_pmic_typec.o out/$q/qcom_pmic_typec_port.o out/$q/qcom_pmic_typec_pdphy.o out/$q/qcom_pmic_typec_pdphy_stub.o
 cp out/$d/tcpm.o "$variant/"
 for f in "$variant"/pmic.o "$variant"/tcpm.o; do
  llvm-readelf -h "$f" | grep AArch64
  llvm-nm -u "$f" | awk '{print $NF}' | sort -u > "$f.imports"
  sha256sum "$f"
 done
 echo "END $variant"
done
echo "OBJECTS ONLY"
