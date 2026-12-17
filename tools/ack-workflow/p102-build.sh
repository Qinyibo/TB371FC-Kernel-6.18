#!/bin/bash
# test-102: bisect the 101/097 death by disabling the DPU node in the DTB.
# PHY still binds and the DSI controllers still probe, but the mdss component
# master cannot complete without the display controller, so the DRM device is
# never registered. Survival => the killer is at/after the DPU bring-up;
# death => it happens in the DSI/PHY path itself.
set -euo pipefail
B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-102-nodpu
SRC=$B/local-test-101-stockphy
STD_DTB=/var/tmp/verify-090/rd/payload/board.dtb
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu

rm -rf "$RUN"; mkdir -p "$RUN"; cp -a "$SRC/payload" "$RUN/payload"; cd "$RUN"
chmod u+w payload/board.dtb
fdtput -t s payload/board.dtb /soc@0/display-subsystem@ae00000/display-controller@ae01000 status disabled
echo "-- DPU status now: $(fdtget -t s payload/board.dtb /soc@0/display-subsystem@ae00000/display-controller@ae01000 status)"
echo "-- DSI status still: $(fdtget -t s payload/board.dtb /soc@0/display-subsystem@ae00000/dsi@ae94000 status)"
sha256sum payload/board.dtb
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
    "$RUN/payload" "$IMAGE" 2>&1 | tail -4
rm -rf readback
python3 "$HELPERS/extract-tb371fc-qemu-inputs.py" "$IMAGE" readback
for n in Image board.dtb initramfs.cpio.gz cmdline; do cmp -- "payload/$n" "readback/$n"; done
echo "readback OK"; sha256sum "$IMAGE"
echo DONE
