#!/bin/bash
# Pack test-095 recovery from the assembled payload, then read it back.
set -euo pipefail

B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-095-ack
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu
REBOOT=$INPUT/m2-adreno/tb371fc-reboot
GENCPIO=$INPUT/m2-adreno/out/usr/gen_init_cpio
MBOOT=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
KEXEC=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
BACKUP=$CARRIER/recovery-backup.img
IMAGE=$RUN/tb371fc-android16-firststage.img

cd "$RUN"
test ! -e "$IMAGE"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$MBOOT"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma

echo "== pack recovery =="
bash "$HELPERS/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$REBOOT" \
    "$CARRIER/r108-v37/out/arch/arm64/boot/Image" "$BACKUP" \
    "$CARRIER/probe-base/s1/bin/busybox" "$GENCPIO" "$MBOOT" "$KEXEC" \
    "$RUN/payload" "$IMAGE"

echo
echo "== read back and compare =="
rm -rf readback
python3 "$HELPERS/extract-tb371fc-qemu-inputs.py" "$IMAGE" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp -- "payload/$name" "readback/$name"
    printf 'cmp %-22s OK\n' "$name"
done
echo "-- sha of packed image and payload inside it --"
sha256sum "$IMAGE"
sha256sum readback/Image readback/board.dtb readback/initramfs.cpio.gz readback/cmdline
echo
echo "== confirm the three ACK modules are the ones inside the packed initramfs =="
gzip -dc readback/initramfs.cpio.gz | cpio --quiet -it > readback/files.txt
wc -l < readback/files.txt
grep -E '^(bin/sdhci-msm\.ko|bin/tb371fc-ktz8866\.ko|bin/panel-novatek-nt36523\.ko)$' readback/files.txt
python3 - readback/initramfs.cpio.gz <<'PY'
import gzip, hashlib, io, sys, tarfile
want = {
    'bin/sdhci-msm.ko': None,
    'bin/tb371fc-ktz8866.ko': None,
    'bin/panel-novatek-nt36523.ko': None,
}
data = gzip.decompress(open(sys.argv[1], 'rb').read())
# minimal newc parser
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
    if name in want:
        found[name] = hashlib.sha256(body).hexdigest()
ackdir = sys.argv[2] if len(sys.argv) > 2 else None
for k in want:
    print(f'{k:34s} sha={found.get(k)}')
PY
echo DONE
