#!/usr/bin/env bash
set -euo pipefail
KSRC=/var/tmp/tb371fc-sync-full-build/src
KOUT=/var/tmp/tb371fc-sync-full-build/out
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
SCRATCH=/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch
export PATH="$LLVM_BIN:$PATH"

# 1. Build patched OOT qcom_pmic_tcpm.ko with real SMB5 set_current_limit + sink-off
W1=/var/tmp/tb371fc-qcom-tcpm-oot
rm -rf "$W1" && mkdir -p "$W1"
cp "$KSRC/drivers/usb/typec/tcpm/qcom/"*.c "$KSRC/drivers/usb/typec/tcpm/qcom/"*.h "$W1/"
cp "$KSRC/drivers/usb/typec/tcpm/qcom/Makefile" "$W1/"
# Patch qcom_pmic_typec_port.c directly from our verified offline patch
patch -d "$W1" -p6 < "$SCRATCH/pd-smb5-icl-v1-offline.patch"
# Upgrade dev_dbg to dev_info for live ICL readback observability
sed -i 's/dev_dbg(port->dev, "tb371fc smb5 icl/dev_info(port->dev, "tb371fc smb5 icl/' "$W1/qcom_pmic_typec_port.c"

make -C "$KOUT" M="$W1" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
cp "$W1/qcom_pmic_tcpm.ko" "$SCRATCH/qcom_pmic_tcpm.ko"
ls -la "$W1/qcom_pmic_tcpm.ko"

# 2. Build tb371fc_pmic2_pd.ko with 5V/500mA qualification overlay (vdd-pdphy-supply = <0xaf>)
W2=/var/tmp/tb371fc-pmic2-pd-oot
rm -rf "$W2" && mkdir -p "$W2"
cat > "$W2/pmic2_pd5.dtso" <<'DTS'
/dts-v1/;
/plugin/;
/ {
	fragment@0 {
		target-path = "/soc@0/spmi@c440000";
		__overlay__ {
			#address-cells = <2>;
			#size-cells = <0>;
			pmic@2 {
				compatible = "qcom,pm8150b", "qcom,spmi-pmic";
				reg = <2 0>;
				#address-cells = <1>;
				#size-cells = <0>;
				vbus: usb-vbus-regulator@1100 {
					compatible = "qcom,pm8150b-vbus-reg";
					reg = <0x1100>;
				};
				typec@1500 {
					compatible = "qcom,pm8150b-typec";
					reg = <0x1500>, <0x1700>;
					interrupts = <2 0x15 0 1>, <2 0x15 1 3>, <2 0x15 2 1>, <2 0x15 3 3>,
						     <2 0x15 4 1>, <2 0x15 5 1>, <2 0x15 6 3>, <2 0x15 7 1>,
						     <2 0x17 0 1>, <2 0x17 1 1>, <2 0x17 2 1>, <2 0x17 3 1>,
						     <2 0x17 4 1>, <2 0x17 5 1>, <2 0x17 6 1>, <2 0x17 7 1>;
					interrupt-names = "or-rid-detect-change", "vpd-detect",
							  "cc-state-change", "vconn-oc",
							  "vbus-change", "attach-detach",
							  "legacy-cable-detect", "try-snk-src-detect",
							  "sig-tx", "sig-rx", "msg-tx", "msg-rx",
							  "msg-tx-failed", "msg-tx-discarded",
							  "msg-rx-discarded", "fr-swap";
					vdd-vbus-supply = <&vbus>;
					vdd-pdphy-supply = <0xaf>;
					connector {
						compatible = "usb-c-connector";
						power-role = "sink";
						data-role = "device";
						op-sink-microwatt = <2500000>;
						/* 5V/3A (USB_COMM), 9V/3A, 12V/2.5A, PPS 3.3-11V/3A */
						sink-pdos = <0x0401912c 0x0002d12c 0x0003c0fa 0xc0dc213c>;
					};
				};
			};
		};
	};
};
DTS

dtc -@ -I dts -O dtb -o "$W2/pmic2_pd5.dtbo" "$W2/pmic2_pd5.dtso"
python3 - "$W2/pmic2_pd5.dtbo" "$W2/tb371fc_pmic2_pd_dtbo.h" <<'PY'
import sys
data = open(sys.argv[1], 'rb').read()
with open(sys.argv[2], 'w') as f:
    f.write('static const u8 tb371fc_pmic2_pd_dtbo[] __aligned(8) = {\n')
    for i in range(0, len(data), 12):
        chunk = data[i:i+12]
        f.write('    ' + ', '.join(f'0x{b:02x}' for b in chunk) + ',\n')
    f.write('};\n')
    f.write(f'static const u32 tb371fc_pmic2_pd_dtbo_len = {len(data)}U;\n')
PY

cp "$SCRATCH/tb371fc_pmic2_pd.c" "$W2/"
cat > "$W2/Makefile" <<'EOF'
obj-m += tb371fc_pmic2_pd.o
EOF
make -C "$KOUT" M="$W2" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
cp "$W2/tb371fc_pmic2_pd.ko" "$SCRATCH/tb371fc_pmic2_pd.ko"
ls -la "$W2/tb371fc_pmic2_pd.ko"
