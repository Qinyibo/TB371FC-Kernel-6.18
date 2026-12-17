#!/usr/bin/env bash
set -euo pipefail

workspace=${TB371FC_SESSION_ROOT:?supply the WSL path to the test workspace}
backup=${TB371FC_ROLLBACK:?supply the verified recovery backup}
project=$workspace/work/TB371FC-continue
helper_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=/var/tmp/tb371fc-los23-local-20261128
previous=$base/local-test-025-ipi-trace
input=/var/tmp/tb371fc-adreno-20261128-ubuntu
carrier=/var/tmp/tb371fc-overnight-20261128
cpio=$input/m2-adreno/out/usr/gen_init_cpio
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
tag=local-test-031-bdev-trace
build=$base/$tag
output=$workspace/outputs/tb371fc-linux618-android16/$tag

mkdir -- "$build"
mkdir -- "$build/payload"
if [ -n "${TB371FC_BDEV_FIXTURE_DIR:-}" ]; then
    (cd "$TB371FC_BDEV_FIXTURE_DIR"; sha256sum -c fixture.sha256)
    cp -- "$TB371FC_BDEV_FIXTURE_DIR/fixture.raw" "$build/fixture.raw"
else
    mkdir -- "$build/tree"
    for cpu in {0..7}; do
        mkdir "$build/tree/cpu$cpu"
        for name in {1..400}; do
            : > "$build/tree/cpu$cpu/file$name"
        done
    done
    mke2fs -q -t ext4 -F -b 4096 -N 4096 -O ^has_journal -E lazy_itable_init=0 \
        -d "$build/tree" "$build/fixture.raw" 32M
fi
e2fsck -fn "$build/fixture.raw"
(cd "$build"; sha256sum fixture.raw > fixture.sha256)

python3 - "$previous" "$build" "$helper_dir/los23-bdev-probe.sh" <<'PY'
from pathlib import Path
import sys

previous, build, script = map(Path, sys.argv[1:])
guard = "/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop 'test storage is not read-only'\n"
init, main, _ = (previous / "init").read_text().partition(guard)
if not main:
    raise ValueError("Missing storage guard in the previous candidate")
start = init.index("ncm_function=")
end = init.index('write_attribute "$gadget/UDC"', start)
init = init[:start] + init[end:]
start = init.index("read -r ncm_iface")
end = init.index("while :; do\n", start)
init = init[:start] + init[end:]
if "ncm_function" in init or "ncm_iface" in init:
    raise ValueError("NCM setup remains in the CDC-only probe")
(build / "init").write_text(init + main + """
log 'CDC-only probe, no runtime image transfer'
if /bin/tb371fc-bdev-probe 2>/dev/kmsg; then
    abort_transfer 'RAM block probe complete'
else
    abort_transfer 'RAM block probe failed'
fi
""".lstrip())
entries = (previous / "files").read_text().splitlines()
if entries.count("file /init init 0755 0 0") != 1:
    raise ValueError("Unexpected initramfs layout")
entries[entries.index("file /init init 0755 0 0")] = f"file /init {build / 'init'} 0755 0 0"
entries.append(f"file /bin/tb371fc-bdev-probe {script} 0755 0 0")
entries.append(f"file /tb371fc-bdev-fixture.raw {build / 'fixture.raw'} 0444 0 0")
(build / "files").write_text("\n".join(entries) + "\n")
PY

payload=$build/payload
(cd "$previous"; "$cpio" -t 0 "$build/files" | gzip -n -9 > "$payload/initramfs.cpio.gz")
cp -- "$previous/payload/"{Image,board.dtb,cmdline,memory-audit.json} "$payload"
(cd "$payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$build/tb371fc-android16-firststage.img
bash "$project/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$input/m2-adreno/tb371fc-reboot" \
    "$carrier/r108-v37/out/arch/arm64/boot/Image" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$cpio" "$mkbootimg" "$kexec" "$payload" "$image"
python3 "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" "$build/readback"
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp -- "$payload/$name" "$build/readback/$name"
done
mkdir -- "$output"
cp -- "$image" "$output"
cp -- "$base/keymint-sdk-libs-transport/"{images.sha256,transport.sha256} "$output/"
cp -- "$previous/image-list" "$output/"
cp -- "$payload/SHA256SUMS" "$output/stage2.sha256"
(cd "$output"; sha256sum "${image##*/}" | tee recovery.sha256)
