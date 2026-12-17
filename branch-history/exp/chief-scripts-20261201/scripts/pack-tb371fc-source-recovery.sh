#!/usr/bin/env bash
set -euo pipefail

if (( $# != 7 )); then
    printf 'Usage: %s linux-run r108-run recovery-backup busybox mkbootimg-checkout kexec-sysroot new-ext4-output-dir\n' "$0" >&2
    exit 2
fi

project=$(cd -- "$(dirname -- "$0")/.." && pwd)
linux_run=$(realpath -e -- "$1")
r108_input=$2
backup=$(realpath -e -- "$3")
busybox=$(realpath -e -- "$4")
mkbootimg=$(realpath -e -- "$5")
kexec=$(realpath -e -- "$6")
run=$(realpath -m -- "$7")
grep -qi 'microsoft.*wsl2' /proc/sys/kernel/osrelease
test "$(findmnt -n -o FSTYPE -T "$(dirname -- "$run")")" = ext4
sha256sum -c "$linux_run/build.sha256"
kernel=$linux_run/out/arch/arm64/boot/Image
board=$linux_run/out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-kexec-source.dtb

mkdir -- "$run"
export TMPDIR=$run
mkdir -- "$run/payload" "$run/bootstrap" "$run/readback"
payload=$run/payload
if [[ -n ${TB371FC_V37_CARRIER:-} ]]; then
    pinned=$(realpath -e -- "$TB371FC_V37_CARRIER")
    printf '%s  %s\n' e22c614aabd6a949bb88f2c012b0db3a118c115498df68a2afe4f889535f9ff1 "$pinned" |
        sha256sum -c -
    mkdir -- "$run/pinned-v37"
    python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$pinned" --out "$run/pinned-v37"
    r108=$run/pinned-v37/kernel
    printf '%s  %s\n' fc5f3832cf4e0f6aa421c3503e036fa7a00be0b05fa0a850a7b977bf66c30569 "$r108" |
        sha256sum -c -
    gen_cpio=$linux_run/out/usr/gen_init_cpio
else
    r108_run=$(realpath -e -- "$r108_input")
    sha256sum -c "$r108_run/build.sha256"
    r108=$r108_run/out/arch/arm64/boot/Image
    gen_cpio=$r108_run/out/usr/gen_init_cpio
fi
unattended=()
stage1_extra=()
cmdline='console=ttyMSM0,115200n8 rdinit=/init loglevel=8 raid=noautodetect initcall_debug'
if [[ -f $linux_run/tb371fc-reboot ]]; then
    unattended=(--unattended "$linux_run/tb371fc-reboot")
    stage1_extra=(--reboot-helper "$linux_run/tb371fc-reboot")
    cmdline+=' console=tty0 clk_ignore_unused panic=5 softlockup_panic=1 hung_task_panic=1'
    if fdtget -tx "$board" /soc@0/spmi@c440000/pmic@0/pon@800 mode-bootloader 2>/dev/null | grep -Fxq 2; then
        cmdline+=' tb371fc.pon-bootloader=1'
    fi
    if [[ $(fdtget -tx "$board" /soc@0/pinctrl@f100000 gpio-reserved-ranges) = '1c 4' ]]; then
        export TB371FC_STAGE1_CAPTURE=1
    fi
fi
bash "$project/scripts/build-tb371fc-linux618-diagnostic.sh" "${unattended[@]}" "$kernel" "$board" "$busybox" \
    "$linux_run/out/usr/gen_init_cpio" "$mkbootimg" "$run/bootstrap/diagnostic.img"
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$run/bootstrap/diagnostic.img" --out "$run/bootstrap"
cmp "$kernel" "$run/bootstrap/kernel"
cmp "$board" "$run/bootstrap/dtb"
cp -- "$kernel" "$payload/Image"
cp -- "$board" "$payload/board.dtb"
cp -- "$run/bootstrap/ramdisk" "$payload/initramfs.cpio.gz"
cp -- "$linux_run/memory-audit.json" "$payload/"
printf '%s\n' "$cmdline" > "$payload/cmdline"
(cd "$payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)

for name in tb371fc-source-recovery.img repeat.img; do
    bash "$project/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff "${stage1_extra[@]}" \
        "$r108" "$backup" "$busybox" "$gen_cpio" "$mkbootimg" "$kexec" "$payload" "$run/$name"
done
candidate=$run/tb371fc-source-recovery.img
cmp "$candidate" "$run/repeat.img"
readback=$run/readback
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$candidate" --out "$readback"
cmp "$readback/kernel" "$r108"
mkdir -- "$readback/stage1" "$readback/stage2"
(cd "$readback/stage1"; gzip -dc ../ramdisk | cpio -id --no-absolute-filenames 'payload/*' 'bin/load-check' 'bin/busybox' 'bin/tb371fc-reboot' 'init' 2>/dev/null || gzip -dc ../ramdisk | cpio -id --no-absolute-filenames 'payload/*' 'bin/load-check' 'bin/busybox' 'init')
cmp "$readback/stage1/bin/load-check" "$project/scripts/tb371fc-r108-source-handoff.sh"
cmp "$readback/stage1/bin/busybox" "$busybox"
if (( ${#stage1_extra[@]} )); then
    cmp "$readback/stage1/bin/tb371fc-reboot" "$linux_run/tb371fc-reboot"
fi
for file in Image board.dtb initramfs.cpio.gz cmdline SHA256SUMS; do
    cmp "$payload/$file" "$readback/stage1/payload/$file"
done
(cd "$readback/stage2"; gzip -dc "$payload/initramfs.cpio.gz" | cpio -id --no-absolute-filenames 'init' 'bin/busybox' 'bin/tb371fc-*')
cmp "$readback/stage2/init" "$project/scripts/tb371fc-linux618-diagnostic-init.sh"
cmp "$readback/stage2/bin/busybox" "$busybox"
if (( ${#unattended[@]} )); then
    cmp "$readback/stage2/bin/tb371fc-reboot" "$linux_run/tb371fc-reboot"
    cmp "$readback/stage2/bin/tb371fc-autoreturn" "$project/scripts/tb371fc-linux618-autoreturn.sh"
    cmp "$readback/stage2/bin/tb371fc-modules" "$project/scripts/tb371fc-linux618-modules.sh"
fi

python3 - "$candidate" "$readback" <<'PY'
import hashlib
from pathlib import Path
import struct
import sys

path, readback = map(Path, sys.argv[1:])
with path.open("rb") as stream:
    header = stream.read(4096)
fields = struct.unpack_from("<10I", header, 8)
if header[:8] != b"ANDROID!" or fields[7:9] != (4096, 2):
    raise ValueError("Unexpected boot v2 header")
cmdline = header[64:576].split(b"\0", 1)[0].split()
if b"watchdog_v2.enable=0" not in cmdline or b"maxcpus=1" not in cmdline:
    raise ValueError("Missing Stage-1 command line settings")
digest = hashlib.sha1()
for name in ("kernel", "ramdisk", "second", "recovery_dtbo", "dtb"):
    part = readback / name
    data = part.read_bytes() if part.is_file() else b""
    digest.update(data)
    digest.update(struct.pack("<I", len(data)))
if header[576:608] != digest.digest() + bytes(12):
    raise ValueError("boot v2 SHA-1 ID mismatch")
if path.stat().st_size > 100 * 1024**2:
    raise ValueError("Recovery exceeds the verified 100 MiB partition capacity")
print("Verified boot v2 ID, Stage-1 bootargs and recovery capacity.")
PY
(cd "$run"; sha256sum tb371fc-source-recovery.img > SHA256SUMS)
printf 'BUILD_ONLY: %s\n' "$candidate"
