#!/bin/bash
# test-097: ACK Image with the TB371FC DSI PHY cfg + the TB371FC panel driver.
set -euo pipefail

B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-097-display
SRC096=$B/local-test-096-sd-redriver
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
REPACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/repack-initramfs.py
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu
PANEL_KO=$ACKSRC/drivers/gpu/drm/panel/panel-novatek-nt36523.ko

rm -rf "$RUN"
mkdir -p "$RUN"
cp -a "$SRC096/payload" "$RUN/payload"
cd "$RUN"

echo "== 1. new Image (DSI PHY cfg inside) =="
cp -- "$ACKOUT/arch/arm64/boot/Image" payload/Image
sha256sum payload/Image
strings payload/Image > /tmp/p097-img.txt || true
echo -n "tb371fc-dsi-phy-7nm in Image: "; grep -c 'tb371fc-dsi-phy-7nm' /tmp/p097-img.txt || echo 0

echo
echo "== 2. TB371FC panel module =="
sha256sum "$PANEL_KO"
strings "$PANEL_KO" > /tmp/p097-ko.txt || true
echo -n "tb371fc-tianma-nt36532 in module: "; grep -c 'tb371fc-tianma-nt36532' /tmp/p097-ko.txt || echo 0
python3 "$REPACK" "$SRC096/payload/initramfs.cpio.gz" "$GENCPIO" payload/initramfs.cpio.gz \
    --replace /bin/panel-novatek-nt36523.ko="$PANEL_KO"

echo
echo "== 3. unchanged pieces =="
sha256sum payload/board.dtb payload/cmdline
echo -n 'DTB timeout-sec: '
fdtget -t x payload/board.dtb /soc@0/watchdog@17c10000 timeout-sec 2>/dev/null || echo 'absent (standard 30 s)'

echo
echo "== 4. SHA256SUMS =="
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS; cat SHA256SUMS)

echo
echo "== 5. payload verification =="
TB371FC_SOURCE_DISPLAY=tianma python3 "$HELPERS/verify-tb371fc-linux618-source.py" \
    payload/Image payload/board.dtb payload/memory-audit.json --display tianma

echo
echo "== 6. pack recovery =="
IMAGE=$RUN/tb371fc-android16-firststage.img
test ! -e "$IMAGE"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
bash "$HELPERS/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$INPUT/m2-adreno/tb371fc-reboot" \
    "$CARRIER/r108-v37/out/arch/arm64/boot/Image" "$CARRIER/recovery-backup.img" \
    "$CARRIER/probe-base/s1/bin/busybox" "$GENCPIO" \
    /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg \
    /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot \
    "$RUN/payload" "$IMAGE" 2>&1 | tail -12

echo
echo "== 7. read back =="
rm -rf readback
python3 "$HELPERS/extract-tb371fc-qemu-inputs.py" "$IMAGE" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp -- "payload/$name" "readback/$name"
    printf 'cmp %-22s OK\n' "$name"
done
sha256sum "$IMAGE"
python3 - readback/initramfs.cpio.gz <<'PY'
import gzip, hashlib, sys
data = gzip.decompress(open(sys.argv[1], 'rb').read())
pos = 0
found = {}
while True:
    if data[pos:pos+6] not in (b'070701', b'070702'):
        break
    hdr = data[pos:pos+110]
    if len(hdr) < 110:
        break
    namesize = int(hdr[94:102], 16)
    filesize = int(hdr[54:62], 16)
    name = data[pos+110:pos+110+namesize-1].decode()
    pos = pos + 110 + namesize
    pos = (pos + 3) & ~3
    body = data[pos:pos+filesize]
    pos = pos + filesize
    pos = (pos + 3) & ~3
    if name == 'TRAILER!!!':
        break
    if name.startswith('bin/') and name.endswith('.ko'):
        found[name] = (filesize, hashlib.sha256(body).hexdigest())
for k in sorted(found):
    print(f'{k:34s} {found[k][0]:>8} bytes  sha={found[k][1]}')
PY
echo DONE
