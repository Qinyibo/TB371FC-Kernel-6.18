#!/usr/bin/env bash
# 106b: embed the verified A650 firmware into the kernel image.
#   * same bytes as the 094-verified initramfs set (sqe c863ceac..., gmu df79fa84...)
#   * device-specific zap path preserved (qcom/sm8250/lenovo/tb371fc/a650_zap.*)
#   * no DTB change, no path dependency, works before and after switch_root
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
FWDIR=/var/tmp/ack-61865-build/fw-embedded
SRC=/var/tmp/verify-094/inner/lib/firmware
LOG=/var/tmp/ack-61865-build/logs/106b-embed-fw.log
: > "$LOG"; exec >> "$LOG" 2>&1

echo "== 1. stage firmware for embedding =="
rm -rf "$FWDIR"
mkdir -p "$FWDIR/qcom/sm8250/lenovo/tb371fc"
cp "$SRC/qcom/a650_sqe.fw" "$SRC/qcom/a650_gmu.bin" "$FWDIR/"
cp "$SRC/qcom/sm8250/lenovo/tb371fc/a650_zap.mdt" \
   "$SRC/qcom/sm8250/lenovo/tb371fc/a650_zap.b00" \
   "$SRC/qcom/sm8250/lenovo/tb371fc/a650_zap.b01" \
   "$SRC/qcom/sm8250/lenovo/tb371fc/a650_zap.b02" \
   "$FWDIR/qcom/sm8250/lenovo/tb371fc/"
find "$FWDIR" -type f -exec sha256sum {} \; | sed 's#/var/tmp/ack-61865-build/fw-embedded/##'

echo
echo "== 2. set CONFIG_EXTRA_FIRMWARE =="
python3 - "$ACKOUT/.config" "$FWDIR" <<'PY'
import sys
cfg, fwdir = sys.argv[1], sys.argv[2]
lines = [
    'CONFIG_EXTRA_FIRMWARE="a650_sqe.fw a650_gmu.bin '
    'qcom/sm8250/lenovo/tb371fc/a650_zap.mdt '
    'qcom/sm8250/lenovo/tb371fc/a650_zap.b00 '
    'qcom/sm8250/lenovo/tb371fc/a650_zap.b01 '
    'qcom/sm8250/lenovo/tb371fc/a650_zap.b02"',
    f'CONFIG_EXTRA_FIRMWARE_DIR="{fwdir}"',
]
text = open(cfg).read()
out = []
seen_fw = seen_dir = False
for line in text.splitlines():
    if line.startswith('CONFIG_EXTRA_FIRMWARE='):
        out.append(lines[0]); seen_fw = True
    elif line.startswith('CONFIG_EXTRA_FIRMWARE_DIR='):
        out.append(lines[1]); seen_dir = True
    else:
        out.append(line)
if not seen_fw:
    out.append(lines[0])
if not seen_dir:
    out.append(lines[1])
open(cfg, 'w').write('\n'.join(out) + '\n')
print('config updated')
PY
grep -n 'CONFIG_EXTRA_FIRMWARE' "$ACKOUT/.config"

echo
echo "== 3. rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|FIRMWARE|OBJCOPY|LD ' | tail -10
echo "rc=${PIPESTATUS[0]}"
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
strings "$ACKOUT/arch/arm64/boot/Image" > /tmp/i106.txt || true
echo -n "a650_sqe.fw referenced: "; grep -c 'a650_sqe.fw' /tmp/i106.txt || echo 0
echo -n "a650_zap path referenced: "; grep -c 'qcom/sm8250/lenovo/tb371fc/a650_zap.mdt' /tmp/i106.txt || echo 0
echo DONE
