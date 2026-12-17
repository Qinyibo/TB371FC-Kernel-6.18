#!/usr/bin/env bash
set -euo pipefail

repo=${1:?project checkout}
baseline=${2:?verified recovery build directory}
run=${3:?new output directory on ext4}
backup=${4:?verified same-device recovery backup}
carrier=/var/tmp/tb371fc-overnight-20261128
asset=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno
mkboot=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg

test "$(stat -c %s "$backup")" -eq 104857600
printf '%s  %s\n' 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7 "$backup" | sha256sum -c -
(cd "$baseline/payload"; sha256sum -c SHA256SUMS)
mkdir -- "$run"
mkdir -- "$run/payload"
cp -- "$baseline/payload/"{Image,board.dtb,cmdline,memory-audit.json} "$run/payload/"
git -C "$repo" show 2bf9253:scripts/los23/native/guard.c > "$run/guard.c"
python3 - "$run/guard.c" <<'PY'
from pathlib import Path
import sys

source = Path(sys.argv[1])
code = source.read_text()
trigger = 'if (strstr(message, "TB371FC_NATIVE_SYS_BOOT_COMPLETED") ||\n            strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_FAIL") ||'
if code.count(trigger) != 1:
    raise ValueError('Unexpected relay completion behavior')
source.write_text(code.replace(trigger, 'if (strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_FAIL") ||', 1))
PY
aarch64-linux-gnu-gcc -static -s -O2 -Wall -Wextra -Werror "$run/guard.c" -o "$run/guard"

python3 - "$baseline/payload/initramfs.cpio.gz" "$run/payload/initramfs.cpio.gz" "$run/guard" <<'PY'
from hashlib import sha256
from pathlib import Path
import gzip
import sys

source, output, guard = map(Path, sys.argv[1:])
new = guard.read_bytes()
archive = gzip.decompress(source.read_bytes())
position = 0
while position + 110 <= len(archive):
    header = archive[position:position + 110]
    if header[:6] != b'070701':
        raise ValueError('Expected newc initramfs')
    size = int(header[54:62], 16)
    namesize = int(header[94:102], 16)
    name_end = position + 110 + namesize
    start = (name_end + 3) & ~3
    end = (start + size + 3) & ~3
    name = archive[position + 110:name_end].rstrip(b'\0')
    if name == b'bin/tb371fc-android-guard':
        original = archive[start:start + size]
        if sha256(original).hexdigest() != 'e12043fd5d1e7de0f0f21bb2bc22756a937a4aaa356b2f03b550aee908278a24':
            raise ValueError('Baseline guard was not the verified test-153 binary')
        header = header[:54] + f'{len(new):08x}'.encode('ascii') + header[62:]
        result = archive[:position] + header + archive[position + 110:start] + new
        result += b'\0' * (-len(new) % 4) + archive[end:]
        output.write_bytes(gzip.compress(result, compresslevel=9, mtime=0))
        break
    if name == b'TRAILER!!!':
        raise ValueError('No guard in baseline image')
    position = end
else:
    raise ValueError('Incomplete baseline image')
PY
sha256sum "$run/guard" > "$run/guard.sha256"
(cd "$run/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)

export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkboot"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$run/tb371fc-android16-firststage.img
bash "$repo/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$asset/tb371fc-reboot" "$carrier/r108-v37/out/arch/arm64/boot/Image" \
    "$backup" "$carrier/probe-base/s1/bin/busybox" "$asset/out/usr/gen_init_cpio" \
    "$mkboot" /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot "$run/payload" "$image"
python3 "$repo/scripts/extract-tb371fc-qemu-inputs.py" "$image" "$run/readback"
for path in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "$run/payload/$path" "$run/readback/$path"
done
gzip -dc "$run/readback/initramfs.cpio.gz" | cpio --quiet -i --to-stdout bin/tb371fc-android-guard > "$run/readback/guard"
cmp "$run/guard" "$run/readback/guard"
test "$(stat -c %s "$image")" -lt 104857600
sha256sum "$image" | tee "$run/recovery.sha256"
