#!/bin/bash
# test-100: same payload as 099, but the initramfs init replays the kernel ring
# buffer as soon as the CDC console is up, so the 0-2.9 s window (including the
# TB371FC_MK markers) becomes visible.
set -euo pipefail

B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-100-dmesgreplay
SRC=$B/local-test-099-markers
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
REPACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/repack-initramfs.py
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu
WORK=/tmp/p100-init

rm -rf "$WORK"; mkdir -p "$WORK"; cd "$WORK"
gzip -dc "$SRC/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames

python3 - <<'PY'
from pathlib import Path
p = Path('/tmp/p100-init/init')
lines = p.read_text().splitlines(keepends=True)
anchor = None
for i, l in enumerate(lines):
    if 'tb371fc-relay-ready' in l and l.lstrip().startswith('['):
        anchor = i
        break
if anchor is None:
    raise SystemExit('anchor not found')
replay = (
    '# replay the kernel ring buffer: the CDC console only appears here, so the\n'
    '# first ~3 s of kernel output (and the TB371FC_MK markers) would be lost.\n'
    '"$bb" dmesg | while IFS= read -r mk_line; do\n'
    '    printf \'<3>%s\\n\' "$mk_line" > /dev/kmsg\n'
    'done\n'
)
lines.insert(anchor + 1, replay)
p.write_text(''.join(lines))
print(f'inserted replay after line {anchor + 1}')
PY

echo "== repack initramfs =="
cp "$WORK/init" /tmp/p100-init.new
python3 "$REPACK" "$SRC/payload/initramfs.cpio.gz" "$GENCPIO" /tmp/p100-initramfs.cpio.gz \
    --replace /init=/tmp/p100-init.new

rm -rf "$RUN"; mkdir -p "$RUN"; cp -a "$SRC/payload" "$RUN/payload"; cd "$RUN"
cp /tmp/p100-initramfs.cpio.gz payload/initramfs.cpio.gz
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS; cat SHA256SUMS)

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
echo "readback OK"
sha256sum "$IMAGE"
echo DONE
