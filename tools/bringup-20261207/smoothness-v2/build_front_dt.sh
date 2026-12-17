#!/usr/bin/env bash
set -euo pipefail
export PATH="/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin"
KSRC="/var/tmp/tb371fc-sync-full-build/src"
KOUT="/var/tmp/tb371fc-sync-full-build/out"
DTB="/var/tmp/tb371fc-fp2-test/prev_unpack/dtb"
WDIR="/var/tmp/tb371fc-front-unified"
rm -rf "$WDIR"
mkdir -p "$WDIR"

# Extract exact phandles from live DTB
python3 - "$DTB" "$WDIR/front-hi1339.dts" <<'PY'
import subprocess, sys, re
dtb, out_dts = sys.argv[1], sys.argv[2]
dts = subprocess.check_output(['dtc', '-I', 'dtb', '-O', 'dts', dtb], text=True, stderr=subprocess.DEVNULL)

def get_phandle(node_hdr):
    idx = dts.find(node_hdr)
    assert idx != -1, f"Missing {node_hdr}"
    chunk = dts[idx:idx+4000]
    m = re.search(r'phandle\s*=\s*<(0x[0-9a-fA-F]+|\d+)>', chunk)
    assert m, f"No phandle in {node_hdr}"
    return m.group(1)

p_pinctrl = get_phandle('pinctrl@f100000 {')
p_camcc   = get_phandle('clock-controller@ad00000 {')
# For regulators-1 children, locate regulators-1 first
r1_idx = dts.find('regulators-1 {')
assert r1_idx != -1
r1 = dts[r1_idx:r1_idx+15000]
def get_r1_phandle(name):
    i = r1.find(name + ' {')
    assert i != -1, f"Missing {name}"
    m = re.search(r'phandle\s*=\s*<(0x[0-9a-fA-F]+|\d+)>', r1[i:i+800])
    assert m, f"No phandle in {name}"
    return m.group(1)

p_smps8 = get_r1_phandle('smps8')
p_bob   = get_r1_phandle('bob')
p_ldo5  = get_r1_phandle('ldo5')
print(f"PHANDLES: pinctrl={p_pinctrl} camcc={p_camcc} smps8={p_smps8} bob={p_bob} ldo5={p_ldo5}")

ov = f"""/dts-v1/;
/plugin/;
/ {{
 fragment@0 {{
  target-path = "/soc@0/rsc@18200000";
  __overlay__ {{
   regulators-tb371fc-front {{
    compatible = "qcom,pm8150l-rpmh-regulators";
    qcom,pmic-id = "c";
    vdd-l2-l3-supply = <{p_smps8}>;
    vdd-l4-l5-l6-supply = <{p_bob}>;
    dv: ldo2 {{
     regulator-name = "tb371fc_front_dig";
     regulator-min-microvolt = <1104000>;
     regulator-max-microvolt = <1104000>;
    }};
    av: ldo4 {{
     regulator-name = "tb371fc_front_ana";
     regulator-min-microvolt = <2800000>;
     regulator-max-microvolt = <2800000>;
    }};
   }};
  }};
 }};
 fragment@1 {{
  target-path = "/soc@0/pinctrl@f100000";
  __overlay__ {{
   fp: tb371fc-front-id-state {{
    reset-pins {{
     pins = "gpio92";
     function = "gpio";
     drive-strength = <2>;
     bias-pull-down;
    }};
    mclk-pins {{
     pins = "gpio95";
     function = "cam_mclk";
     drive-strength = <16>;
     bias-disable;
    }};
   }};
  }};
 }};
 fragment@2 {{
  target-path = "/soc@0/cci@ac50000";
  __overlay__ {{
   status = "okay";
  }};
 }};
 fragment@3 {{
  target-path = "/soc@0/cci@ac50000/i2c-bus@0";
  __overlay__ {{
   #address-cells = <1>;
   #size-cells = <0>;
   camera@20 {{
    compatible = "lenovo,tb371fc-hi1339-raw";
    reg = <0x20>;
    clocks = <{p_camcc} 0x4b>;
    assigned-clocks = <{p_camcc} 0x4b>;
    assigned-clock-rates = <24000000>;
    reset-gpios = <{p_pinctrl} 92 1>;
    pinctrl-names = "default";
    pinctrl-0 = <&fp>;
    vddio-supply = <{p_ldo5}>;
    vdda-supply = <&av>;
    vddd-supply = <&dv>;
    port {{
     sensor_tx: endpoint {{
      clock-lanes = <0>;
      data-lanes = <1 2 3 4>;
      link-frequencies = /bits/ 64 <624000000>;
      remote-endpoint = <&cam_rx>;
     }};
    }};
   }};
  }};
 }};
 fragment@4 {{
  target-path = "/soc@0/camss@ac6a000/ports/port@1";
  __overlay__ {{
   cam_rx: endpoint {{
    bus-type = <4>;
    clock-lanes = <7>;
    data-lanes = <0 1 2 3>;
    remote-endpoint = <&sensor_tx>;
   }};
  }};
 }};
}};
"""
open(out_dts, 'w').write(ov)
PY

dtc -@ -I dts -O dtb -o "$WDIR/front-hi1339.dtbo" "$WDIR/front-hi1339.dts"
xxd -i -n front_hi1339_dtbo "$WDIR/front-hi1339.dtbo" > "$WDIR/front-hi1339-dtbo.h"

cat > "$WDIR/tb371fc_front_hi1339_dt.c" <<'EOF'
// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/of.h>
#include "front-hi1339-dtbo.h"

static int overlay_id = -1;

static int __init tb371fc_front_dt_init(void)
{
	int rc;
	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return -ENODEV;
	rc = of_overlay_fdt_apply(front_hi1339_dtbo, front_hi1339_dtbo_len,
				  &overlay_id, NULL);
	pr_info("TB371FC_FRONT_HI1339_DT overlay rc=%d id=%d\n", rc, overlay_id);
	if (rc && overlay_id >= 0) {
		of_overlay_remove(&overlay_id);
		overlay_id = -1;
	}
	return rc;
}

static void __exit tb371fc_front_dt_exit(void)
{
	if (overlay_id >= 0)
		of_overlay_remove(&overlay_id);
}

module_init(tb371fc_front_dt_init);
module_exit(tb371fc_front_dt_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC unified front camera Hi1339 + CCI1 + CAMSS DT overlay");
EOF

echo 'obj-m := tb371fc_front_hi1339_dt.o' > "$WDIR/Makefile"
make -C "$KSRC" O="$KOUT" M="$WDIR" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules -j"$(nproc)"
cp -a "$WDIR/tb371fc_front_hi1339_dt.ko" /mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/front_cam_kos/
llvm-strip --strip-debug /mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/front_cam_kos/tb371fc_front_hi1339_dt.ko
ls -lh /mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/front_cam_kos/tb371fc_front_hi1339_dt.ko