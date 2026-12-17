#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/tb371fc-sync-full-build/src
OUT=/var/tmp/tb371fc-sync-full-build/out
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
export PATH="$LLVM_BIN:$PATH"

GTDIR=/var/tmp/tb371fc-sync-full-build/oot/gt9772
mkdir -p "$GTDIR"

cat <<'DTS' > "$GTDIR/af.dts"
/dts-v1/;
/plugin/;
/ {
 fragment@0 {
  target-path = "/soc@0/rsc@18200000";
  __overlay__ {
   regulators-tb371fc-focus {
    compatible = "qcom,pm8150l-rpmh-regulators";
    qcom,pmic-id = "c";
    vdd-l7-l11-supply = <0xe1>;
    af: ldo7 {
     regulator-name = "tb371fc_rear_vaf";
     regulator-min-microvolt = <2800000>;
     regulator-max-microvolt = <2800000>;
    };
   };
  };
 };
 fragment@1 {
  target-path = "/soc@0/cci@ac4f000/i2c-bus@0";
  __overlay__ {
   #address-cells = <1>;
   #size-cells = <0>;
   focus@c {
    compatible = "lenovo,tb371fc-gt9772";
    reg = <0x0c>;
    vaf-supply = <&af>;
    vio-supply = <0x117>;
   };
  };
 };
};
DTS

dtc -I dts -O dtb -o "$GTDIR/af.dtbo" "$GTDIR/af.dts"
python3 - <<'PY'
data = open('/var/tmp/tb371fc-sync-full-build/oot/gt9772/af.dtbo', 'rb').read()
with open('/var/tmp/tb371fc-sync-full-build/oot/gt9772/af-dtbo.h', 'w') as f:
    f.write('static const u8 af_dtbo[] __aligned(8) = {\n')
    for i in range(0, len(data), 16):
        chunk = ', '.join(f'0x{b:02x}' for b in data[i:i+16])
        f.write(f' {chunk},\n')
    f.write('};\n')
print(f'Generated af-dtbo.h ({len(data)} bytes)')
PY

git -C /mnt/d/TB371FC-Kernel-Evolution show ef97d2f:tools/camera/rear-focus/stock-ldoc7/tb371fc_gt9772.c > "$GTDIR/tb371fc_gt9772.c"

python3 - <<'PY'
p = '/var/tmp/tb371fc-sync-full-build/oot/gt9772/tb371fc_gt9772.c'
s = open(p).read()
s = s.replace('struct regulator *vaf;', 'struct regulator *vaf;\n struct regulator *vio;', 1)
s = s.replace(
    'rc = regulator_enable(a->vaf);\n if (rc) goto out;',
    'rc = regulator_enable(a->vio);\n if (rc) goto out;\n rc = regulator_enable(a->vaf);\n if (rc) { regulator_disable(a->vio); goto out; }',
    1
)
s = s.replace(
    'off:\n regulator_disable(a->vaf);',
    'off:\n regulator_disable(a->vaf);\n regulator_disable(a->vio);',
    1
)
s = s.replace(
    '   regulator_disable(a->vaf);\n }',
    '   regulator_disable(a->vaf);\n   regulator_disable(a->vio);\n }',
    1
)
s = s.replace(
    'a->vaf=devm_regulator_get(a->dev,"vaf");\n if (IS_ERR(a->vaf)) return PTR_ERR(a->vaf);',
    'a->vio=devm_regulator_get(a->dev,"vio");\n if (IS_ERR(a->vio)) return PTR_ERR(a->vio);\n a->vaf=devm_regulator_get(a->dev,"vaf");\n if (IS_ERR(a->vaf)) return PTR_ERR(a->vaf);',
    1
)
s = s.replace(
    'rc=regulator_enable(a->vaf);\n if (rc) return dev_err_probe(a->dev,rc,"stock VAF enable\\n");',
    'rc=regulator_enable(a->vio);\n if (rc) return dev_err_probe(a->dev,rc,"stock VIO enable\\n");\n rc=regulator_enable(a->vaf);\n if (rc) { regulator_disable(a->vio); return dev_err_probe(a->dev,rc,"stock VAF enable\\n"); }',
    1
)
s = s.replace(
    '   rc=regulator_disable(a->vaf);',
    '   rc=regulator_disable(a->vaf);\n   regulator_disable(a->vio);',
    1
)
s = s.replace(
    ' regulator_disable(a->vaf);\n if (v < 0)',
    ' regulator_disable(a->vaf);\n regulator_disable(a->vio);\n if (v < 0)',
    1
)
open(p, 'w').write(s)
print('Patched tb371fc_gt9772.c with vio regulator')
PY

make -C "$SRC" O="$OUT" M="$GTDIR" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
llvm-strip --strip-debug "$GTDIR/tb371fc_gt9772.ko"
cp "$GTDIR/tb371fc_gt9772.ko" /mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/tb371fc_gt9772.ko
ls -lh "$GTDIR/tb371fc_gt9772.ko"
