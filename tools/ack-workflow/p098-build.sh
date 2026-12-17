#!/bin/bash
# test-098: isolate the 097 hang. Same Image, same payload, but the TB371FC
# panel module is swapped back to the stock ACK build (which does not match our
# panel compatible, so the panel never binds). If it still hangs, the defect is
# in the DSI PHY/controller init inside the Image; if it survives, it is the
# panel driver.
set -euo pipefail

B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-098-nopanel
SRC097=$B/local-test-097-display
ACKOUT=/var/tmp/ack-61865-build/out
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
REPACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/repack-initramfs.py
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu
STOCK_PANEL=$ACKOUT/drivers/gpu/drm/panel/panel-novatek-nt36523.ko

rm -rf "$RUN"; mkdir -p "$RUN"; cp -a "$SRC097/payload" "$RUN/payload"; cd "$RUN"
echo "== stock ACK panel module (no tb371fc entries) =="
sha256sum "$STOCK_PANEL"
strings "$STOCK_PANEL" > /tmp/p098-ko.txt || true
echo -n "tb371fc-tianma-nt36532 occurrences: "; grep -c 'tb371fc-tianma-nt36532' /tmp/p098-ko.txt || echo 0

echo
echo "== repack initramfs with the stock panel module =="
python3 "$REPACK" "$SRC097/payload/initramfs.cpio.gz" "$GENCPIO" payload/initramfs.cpio.gz \
    --replace /bin/panel-novatek-nt36523.ko="$STOCK_PANEL"

echo
echo "== Image unchanged (still has the DSI PHY cfg) =="
sha256sum payload/Image

echo
echo "== SHA256SUMS =="
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS; cat SHA256SUMS)

echo
echo "== pack =="
IMAGE=$RUN/tb371fc-android16-firststage.img
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
bash "$HELPERS/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$INPUT/m2-adreno/tb371fc-reboot" \
    "$CARRIER/r108-v37/out/arch/arm64/boot/Image" "$CARRIER/recovery-backup.img" \
    "$CARRIER/probe-base/s1/bin/busybox" "$GENCPIO" \
    /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg \
    /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot \
    "$RUN/payload" "$IMAGE" 2>&1 | tail -6
rm -rf readback
python3 "$HELPERS/extract-tb371fc-qemu-inputs.py" "$IMAGE" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do cmp -- "payload/$name" "readback/$name"; done
echo "readback OK"
sha256sum "$IMAGE"
echo DONE
