#!/usr/bin/env bash
set -euo pipefail

workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
backup=${TB371FC_ROLLBACK:?set the verified same-device recovery backup path}
baseline=${1:?expected a verified WSL build directory}
run=${2:?expected a fresh WSL output directory}
variant=${3:?choose handoff-delay, usb-composite, single-cpu, or audit-off}
case $variant in
    handoff-delay|usb-composite) cmdline_append= ;;
    single-cpu) cmdline_append=maxcpus=1 ;;
    audit-off) cmdline_append=audit=0 ;;
    *) printf 'Unknown contrast: %s\n' "$variant" >&2; exit 2 ;;
esac
project=$(realpath "$(dirname "${BASH_SOURCE[0]}")/../../../..")
input=/var/tmp/tb371fc-adreno-20261128-ubuntu
carrier=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
cpio_gen=$input/m2-adreno/out/usr/gen_init_cpio
candidate=$workspace/outputs/tb371fc-linux618-android16/${run##*/}
baseline=$(realpath -e "$baseline")
test -s "$baseline/image-list"
test ! -e "$candidate"
(cd "$baseline/payload"; sha256sum -c SHA256SUMS)
printf '%s  %s\n' 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7 "$backup" | sha256sum -c -
test "$(stat -c %s "$backup")" -eq 104857600
mkdir -- "$run"
run=$(realpath -e "$run")
mkdir -- "$run/payload"
cp -- "$baseline/payload/"{Image,board.dtb,cmdline,memory-audit.json} "$run/payload/"
cp -- "$baseline/image-list" "$run/"

if [ -n "$cmdline_append" ]; then
    if grep -qE "(^| )${cmdline_append%%=*}=" "$run/payload/cmdline"; then
        printf 'Baseline already specifies %s\n' "${cmdline_append%%=*}" >&2
        exit 2
    fi
    cp -- "$baseline/payload/initramfs.cpio.gz" "$run/payload/"
    printf '%s %s\n' "$(cat "$run/payload/cmdline")" "$cmdline_append" > "$run/payload/cmdline"
else
    python3 - "$baseline/payload/initramfs.cpio.gz" "$run/payload/initramfs.cpio.gz" "$variant" <<'PY'
from pathlib import Path
import gzip
import sys

source, output, variant = sys.argv[1:]
archive = gzip.decompress(Path(source).read_bytes())
position = 0
while position + 110 <= len(archive):
    header = archive[position:position + 110]
    if header[:6] != b"070701":
        raise ValueError("Expected newc initramfs")
    size = int(header[54:62], 16)
    name_size = int(header[94:102], 16)
    name_end = position + 110 + name_size
    start = (name_end + 3) & ~3
    end = (start + size + 3) & ~3
    name = archive[position + 110:name_end].rstrip(b"\0")
    if name == b"TRAILER!!!":
        break
    if name == b"init":
        break
    position = end
if name != b"init":
    raise ValueError("No init in baseline ramdisk")

init = archive[start:start + size]
hold = r'''# Keep the completed SD stage alive before starting Android init.
handoff_elapsed=0
while [ "$handoff_elapsed" -lt 120 ]; do
    read -r up _ < /proc/uptime
    read -r watchdog_left 2>/dev/null < /sys/class/watchdog/watchdog0/timeleft || watchdog_left=unavailable
    printf '<3>TB371FC_HANDOFF_HOLD elapsed=%s target=120 uptime=%s watchdog_left=%s\n' \
        "$handoff_elapsed" "$up" "$watchdog_left" > /dev/kmsg
    "$bb" sleep 10
    handoff_elapsed=$((handoff_elapsed + 10))
done
read -r up _ < /proc/uptime
printf '<3>TB371FC_HANDOFF_RELEASE uptime=%s\n' "$up" > /dev/kmsg
'''.encode('ascii')
if variant == 'handoff-delay':
    anchor = b"exec /bin/tb371fc-android-guard handoff 2>/dev/kmsg\n"
    if not init.endswith(anchor):
        raise ValueError("Expected a terminal Android handoff")
    replacement = hold + anchor
else:
    anchor = b'write_attribute "$gadget/bDeviceClass" 0x02\nwrite_attribute "$gadget/bDeviceSubClass" 0x02\n'
    replacement = (b'write_attribute "$gadget/bDeviceClass" 0xef\n'
                   b'write_attribute "$gadget/bDeviceSubClass" 0x02\n'
                   b'write_attribute "$gadget/bDeviceProtocol" 0x01\n')
if init.count(anchor) != 1:
    raise ValueError("Expected exactly one contrast insertion point")
updated = init.replace(anchor, replacement, 1)
Path(output).with_name('init').write_bytes(updated)
header = header[:54] + f"{len(updated):08x}".encode('ascii') + header[62:]
result = archive[:position] + header + archive[position + 110:start]
result += updated + b"\0" * (-len(updated) % 4) + archive[end:]
Path(output).write_bytes(gzip.compress(result, compresslevel=9, mtime=0))
PY
    sh -n "$run/payload/init"
fi
(cd "$run/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)

image=$run/tb371fc-android16-firststage.img
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
bash "$project/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$input/m2-adreno/tb371fc-reboot" \
    "$carrier/r108-v37/out/arch/arm64/boot/Image" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$cpio_gen" "$mkbootimg" "$kexec" "$run/payload" "$image"
python3 "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" "$run/readback"
for file in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp -- "$run/payload/$file" "$run/readback/$file"
done
test "$(stat -c %s "$image")" -le 104857600
mkdir -- "$candidate"
cp -- "$image" "$run/image-list" "$candidate/"
cp -- "$run/payload/SHA256SUMS" "$candidate/stage2.sha256"
cp -- "$run/payload/cmdline" "$candidate/cmdline.txt"
(cd "$candidate"; sha256sum "${image##*/}" > recovery.sha256; cat recovery.sha256)
