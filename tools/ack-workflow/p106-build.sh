#!/usr/bin/env bash
# test-106: make the A650 firmware reachable after switch_root.
#   * DTB zap firmware-name flattened to a650_zap.mdt (found in /vendor/firmware)
#   * initramfs init points firmware_class.path at /vendor/firmware early
#   * keeps the PM fix and the 180 s delayed DSI probe
set -euo pipefail
B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-106-fwpath
SRC=$B/local-test-105-pmfix-delay
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu
REPACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/repack-initramfs.py

rm -rf "$RUN"; mkdir -p "$RUN"; cp -a "$SRC/payload" "$RUN/payload"; cd "$RUN"

echo "== 1. DTB: flatten zap firmware-name =="
chmod u+w payload/board.dtb
echo "before: $(fdtget -t s payload/board.dtb /soc@0/gpu@3d00000/zap-shader firmware-name)"
fdtput -t s payload/board.dtb /soc@0/gpu@3d00000/zap-shader firmware-name a650_zap.mdt
echo "after : $(fdtget -t s payload/board.dtb /soc@0/gpu@3d00000/zap-shader firmware-name)"
sha256sum payload/board.dtb

echo
echo "== 2. initramfs init: set firmware_class.path early =="
W=/tmp/p106-init
rm -rf "$W"; mkdir -p "$W"; cd "$W"
gzip -dc "$SRC/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames
python3 - "$W/init" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
if 'firmware_class' in s:
    print('already patched'); sys.exit(0)
anchor = '"$bb" mount -t sysfs sysfs /sys || stop \'could not mount sysfs\'\n'
if anchor not in s:
    raise SystemExit('anchor not found')
block = anchor + '''
# Adreno firmware must stay reachable after switch_root: the GPU is brought up
# long after the initramfs is gone, and /vendor/firmware already ships the
# a650 set with the flat names the driver asks for.
if [ -w /sys/module/firmware_class/parameters/path ]; then
    printf '%s' /vendor/firmware > /sys/module/firmware_class/parameters/path
    log "firmware_class.path=/vendor/firmware"
fi
'''
s = s.replace(anchor, block, 1)
open(p, 'w').write(s)
print('patched init')
PY
cp "$W/init" /tmp/p106-init.new
grep -n -A3 'firmware_class' /tmp/p106-init.new | head -8

echo
echo "== 3. repack initramfs =="
cd "$RUN"
python3 "$REPACK" "$SRC/payload/initramfs.cpio.gz" "$GENCPIO" payload/initramfs.cpio.gz \
    --replace /init=/tmp/p106-init.new
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS; cat SHA256SUMS)

echo
echo "== 4. verify payload =="
TB371FC_SOURCE_DISPLAY=tianma python3 "$HELPERS/verify-tb371fc-linux618-source.py" \
    payload/Image payload/board.dtb payload/memory-audit.json --display tianma

echo
echo "== 5. pack recovery =="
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
