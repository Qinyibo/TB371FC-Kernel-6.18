#!/bin/bash
# test-102b: correct baseline per review.
#   Image : ACK with the TB371FC dedicated DSI PHY cfg restored (markers kept)
#   DTB   : DPU node disabled, DSI + PHY enabled
#   payload: 098 (stock panel module, so the panel can never bind)
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
B=/var/tmp/tb371fc-los23-local-20261128
SRC=$B/local-test-098-nopanel
RUN=$B/local-test-102-nodpu-b
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu
LOG=/var/tmp/ack-61865-build/logs/102b.log
: > "$LOG"; exec >> "$LOG" 2>&1

F=$ACKSRC/drivers/gpu/drm/msm/dsi/phy/dsi_phy.c
echo "== restore TB371FC dedicated cfg =="
python3 - "$F" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
old = '''	{ .compatible = "lenovo,tb371fc-dsi-phy-7nm",
	  .data = &dsi_phy_7nm_cfgs },'''
new = '''	{ .compatible = "lenovo,tb371fc-dsi-phy-7nm",
	  .data = &dsi_phy_7nm_tb371fc_cfgs },'''
if old in s:
    open(p, "w").write(s.replace(old, new, 1)); print("restored")
else:
    print("already tb371fc cfg" if new in s else "ANCHOR MISSING")
PY
grep -n -A2 'lenovo,tb371fc-dsi-phy-7nm' "$F"

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | tail -4
ls -l "$ACKOUT/arch/arm64/boot/Image"; sha256sum "$ACKOUT/arch/arm64/boot/Image"

echo
echo "== assemble payload from 098 =="
rm -rf "$RUN"; mkdir -p "$RUN"; cp -a "$SRC/payload" "$RUN/payload"; cd "$RUN"
cp -- "$ACKOUT/arch/arm64/boot/Image" payload/Image
chmod u+w payload/board.dtb
fdtput -t s payload/board.dtb /soc@0/display-subsystem@ae00000/display-controller@ae01000 status disabled
echo "DPU status : $(fdtget -t s payload/board.dtb /soc@0/display-subsystem@ae00000/display-controller@ae01000 status)"
echo "DSI0 status: $(fdtget -t s payload/board.dtb /soc@0/display-subsystem@ae00000/dsi@ae94000 status)"
echo "PHY0 status: $(fdtget -t s payload/board.dtb /soc@0/display-subsystem@ae00000/phy@ae94400 status)"
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS; cat SHA256SUMS)
TB371FC_SOURCE_DISPLAY=tianma python3 "$HELPERS/verify-tb371fc-linux618-source.py" \
    payload/Image payload/board.dtb payload/memory-audit.json --display tianma

IMAGE=$RUN/tb371fc-android16-firststage.img
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
bash "$HELPERS/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$INPUT/m2-adreno/tb371fc-reboot" \
    "$CARRIER/r108-v37/out/arch/arm64/boot/Image" "$CARRIER/recovery-backup.img" \
    "$CARRIER/probe-base/s1/bin/busybox" "$GENCPIO" \
    /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg \
    /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot \
    "$RUN/payload" "$IMAGE" 2>&1 | tail -3
rm -rf readback
python3 "$HELPERS/extract-tb371fc-qemu-inputs.py" "$IMAGE" readback
for n in Image board.dtb initramfs.cpio.gz cmdline; do cmp -- "payload/$n" "readback/$n"; done
echo "readback OK"; sha256sum "$IMAGE"
echo DONE
