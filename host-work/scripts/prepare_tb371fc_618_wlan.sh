#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "$0")" && pwd)
project=$here/TB371FC-Kernel-Evolution
work=/var/tmp/tb371fc-evolution-6.18.64/native-display
source=$work/source
out=$work/complete-out
qcom=arch/arm64/boot/dts/qcom
variant=sm8250-lenovo-tb371fc-usb2-display-tianma-pcie
test ! -e "$source/$qcom/$variant.dts"

cat > "$source/$qcom/$variant.dts" <<'EOF'
// SPDX-License-Identifier: BSD-3-Clause
#include "sm8250-lenovo-tb371fc-usb2-display-tianma.dts"

/ {
	qca6390-pmu {
		compatible = "qcom,qca6390-pmu";

		pinctrl-names = "default";
		pinctrl-0 = <&wlan_en_default>;

		vddaon-supply = <&vreg_s6a>;
		vddpmu-supply = <&vreg_s6a>;
		vddrfa0p95-supply = <&vreg_s6a>;
		vddrfa1p3-supply = <&vreg_s8c>;
		vddrfa1p9-supply = <&vreg_s5a>;
		vddpcie1p3-supply = <&vreg_s8c>;
		vddpcie1p9-supply = <&vreg_s5a>;
		vddio-supply = <&vreg_s4a>;

		wlan-enable-gpios = <&tlmm 20 GPIO_ACTIVE_HIGH>;

		regulators {
			vreg_pmu_rfa_cmn: ldo0 {
				regulator-name = "vreg_pmu_rfa_cmn";
			};

			vreg_pmu_aon_0p59: ldo1 {
				regulator-name = "vreg_pmu_aon_0p59";
			};

			vreg_pmu_wlcx_0p8: ldo2 {
				regulator-name = "vreg_pmu_wlcx_0p8";
			};

			vreg_pmu_wlmx_0p85: ldo3 {
				regulator-name = "vreg_pmu_wlmx_0p85";
			};

			vreg_pmu_rfa_0p8: ldo5 {
				regulator-name = "vreg_pmu_rfa_0p8";
			};

			vreg_pmu_rfa_1p2: ldo6 {
				regulator-name = "vreg_pmu_rfa_1p2";
			};

			vreg_pmu_rfa_1p7: ldo7 {
				regulator-name = "vreg_pmu_rfa_1p7";
			};

			vreg_pmu_pcie_0p9: ldo8 {
				regulator-name = "vreg_pmu_pcie_0p9";
			};

			vreg_pmu_pcie_1p8: ldo9 {
				regulator-name = "vreg_pmu_pcie_1p8";
			};
		};
	};
};

&pcie0 {
	status = "okay";
};

&pcie0_phy {
	vdda-phy-supply = <&vreg_l5a>;
	vdda-pll-supply = <&vreg_l9a>;
	status = "okay";
};

&pcieport0 {
	wifi@0 {
		compatible = "pci17cb,1101";
		reg = <0x10000 0 0 0 0>;

		vddrfacmn-supply = <&vreg_pmu_rfa_cmn>;
		vddaon-supply = <&vreg_pmu_aon_0p59>;
		vddwlcx-supply = <&vreg_pmu_wlcx_0p8>;
		vddwlmx-supply = <&vreg_pmu_wlmx_0p85>;
		vddrfa0p8-supply = <&vreg_pmu_rfa_0p8>;
		vddrfa1p2-supply = <&vreg_pmu_rfa_1p2>;
		vddrfa1p7-supply = <&vreg_pmu_rfa_1p7>;
		vddpcie0p9-supply = <&vreg_pmu_pcie_0p9>;
		vddpcie1p8-supply = <&vreg_pmu_pcie_1p8>;
	};
};

&tlmm {
	wlan_en_default: wlan-en-default-state {
		pins = "gpio20";
		function = "gpio";
		drive-strength = <16>;
		bias-disable;
	};
};
EOF

python3 - "$source/$qcom/Makefile" "$variant" <<'PY'
from pathlib import Path
import sys

file, variant = sys.argv[1:]
path = Path(file)
source = path.read_text()
anchor = 'dtb-$(CONFIG_ARCH_QCOM)\t+= sm8250-lenovo-tb371fc-usb2-display-tianma-adreno.dtb\n'
assert source.count(anchor) == 1
path.write_text(source.replace(anchor, anchor + f'dtb-$(CONFIG_ARCH_QCOM)\t+= {variant}.dtb\n'))
PY

index=$(mktemp -d "$work/pcie-export.XXXXXX")
export GIT_INDEX_FILE=$index/index
git -C "$source" read-tree HEAD
for patch in "$project"/patches/platform/*.patch "$project"/patches/display/*.patch \
             "$project"/patches/touch/*.patch "$project"/patches/prototype/000[12]*.patch; do
    git -C "$source" apply --cached --whitespace=error-all "$patch"
done
base=$(git -C "$source" write-tree)
git -C "$source" add -- "$qcom/Makefile" "$qcom/$variant.dts"
git -C "$source" diff --cached --check "$base"
patch=$project/patches/prototype/0003-arm64-dts-tb371fc-add-qca6390-pcie0-variant.patch
git -C "$source" diff --cached --full-index "$base" -- "$qcom" > "$patch"
git -C "$source" read-tree "$base"
git -C "$source" apply --check --cached --whitespace=error-all "$patch"
unset GIT_INDEX_FILE

cp "$out/.config" "$work/config-before-pcie-wlan"
export ARCH=arm64 LLVM=-21 LOCALVERSION=
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP="$(git -C "$source" show -s --format=%cD HEAD)"
(cd "$out"; "$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" \
    "$project/configs/tb371fc-linux618-pcie-wlan.config")
make -C "$source" O="$out" olddefconfig
for sym in PCIE_QCOM PCI_MSI PHY_QCOM_QMP_PCIE POWER_SEQUENCING POWER_SEQUENCING_QCOM_WCN PCI_PWRCTRL_PWRSEQ; do
    grep -Fx "CONFIG_$sym=y" "$out/.config"
done
grep -Fx CONFIG_ATH11K=m "$out/.config"
grep -Fx CONFIG_ATH11K_PCI=m "$out/.config"
make -C "$source" O="$out" -j"$(nproc)" Image "qcom/$variant.dtb"
cat "$out/include/config/kernel.release"
sha256sum "$out/arch/arm64/boot/Image" "$out/$qcom/$variant.dtb" "$out/.config"
