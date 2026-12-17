#!/usr/bin/env bash
# test-104: full display restored (original DTB, TB371FC PHY cfg, our panel
# driver, dual DSI, DPU) plus fw_devlink=off on the payload cmdline.
#
# Rationale: ACK's clk core holds bootloader-enabled clocks until the consumer
# device's sync_state runs (fw_devlink).  The DSI device binding completes that
# wait, releasing the display clocks a few seconds later.  The 094 kernel has no
# such machinery.  fw_devlink=off reproduces the 094 behaviour without touching
# source.
set -euo pipefail
B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-104-fwdevlink
SRC=$B/local-test-097-display            # full display payload, original DTB
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu

rm -rf "$RUN"; mkdir -p "$RUN"; cp -a "$SRC/payload" "$RUN/payload"; cd "$RUN"

echo "== DTB check (must be the original one) =="
sha256sum payload/board.dtb
for n in display-controller@ae01000 dsi@ae94000 dsi@ae96000 phy@ae94400; do
    printf '%-30s status=%-8s compatible=%s\n' "$n" \
      "$(fdtget -t s payload/board.dtb /soc@0/display-subsystem@ae00000/$n status)" \
      "$(fdtget -t s payload/board.dtb /soc@0/display-subsystem@ae00000/$n compatible)"
done

echo
echo "== cmdline: add fw_devlink=off =="
orig=$(cat payload/cmdline)
printf '%s fw_devlink=off\n' "$orig" > payload/cmdline
cat payload/cmdline

echo
echo "== SHA256SUMS =="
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
