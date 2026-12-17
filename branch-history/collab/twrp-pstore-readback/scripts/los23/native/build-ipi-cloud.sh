#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
previous=$(realpath "${1:?supply native-test-010-apex-label}")
tianma=$(realpath "${2:?supply the prior Tianma hardware run}")
kernel=$(realpath "${3:?supply the CSD kernel output directory}")
transport=$(realpath "${4:?supply the audited RAM transport directory}")
output=${5:?supply a new output directory}
cloud=$(realpath "$tianma/../..")
mkbootimg=$cloud/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
sysroot=$cloud/tool-cache/noble-arm64-r108/sysroot
cpio=$tianma/linux/out/usr/gen_init_cpio

(cd "$kernel"; sha256sum -c android-image.sha256)
for symbol in EVENT_TRACING CSD_LOCK_WAIT_DEBUG USB_CONFIGFS_NCM WATCHDOG_HANDLE_BOOT_ENABLED; do
    grep -Fx "CONFIG_${symbol}=y" "$kernel/.config"
done
(cd "$transport"; sha256sum -c transport.sha256)
mkdir "$output"
cd "$output"
mkdir payload transfer
cp "$previous/"{guard,receive-sparse,fstab.first} .
cp "$previous/payload/"{board.dtb,memory-audit.json} payload/
cp "$kernel/arch/arm64/boot/Image" payload/
"${TB371FC_CROSS_CC:-aarch64-linux-gnu-gcc-12}" -static -s -O2 -Wall -Wextra -Werror \
    "$project/scripts/los23/native/tb371fc-cdc-receive.c" -o receive-ncm

python3 - "$previous" "$transport" <<'PY'
from pathlib import Path
import sys

previous, transport = map(Path, sys.argv[1:])
init = (previous / "init").read_text()


def replace(old, new):
    global init
    if init.count(old) != 1:
        raise ValueError(f"Expected one init anchor: {old}")
    init = init.replace(old, new)


replace('write_attribute "$gadget/UDC" "${udc##*/}"', '''abort_transfer()
{
    log "$*"
    /bin/tb371fc-reboot
    "$bb" reboot -f
    exit 1
}
ncm=$gadget/functions/ncm.usb0
"$bb" mkdir "$ncm" || abort_transfer 'could not create USB NCM'
write_attribute "$gadget/bDeviceClass" 0xef
write_attribute "$gadget/bDeviceSubClass" 0x02
write_attribute "$gadget/bDeviceProtocol" 0x01
write_attribute "$gadget/idProduct" 0x0105
write_attribute "$ncm/dev_addr" 02:37:1f:c0:00:02
write_attribute "$ncm/host_addr" 02:37:1f:c0:00:01
"$bb" ln -s "$ncm" "$config/ncm.usb0" || abort_transfer 'could not link USB NCM'
write_attribute "$gadget/UDC" "${udc##*/}"
read -r ncm_iface < "$ncm/ifname" || abort_transfer 'missing USB NCM interface'
"$bb" ip addr add 192.168.237.2/30 dev "$ncm_iface" || abort_transfer 'USB NCM address failed'
"$bb" ip link set "$ncm_iface" up || abort_transfer 'USB NCM link failed'
"$bb" sed "s/^interface .*/interface $ncm_iface/" /tb371fc-udhcpd.conf > /dev/tb371fc-udhcpd.conf
"$bb" udhcpd -f -S /dev/tb371fc-udhcpd.conf &
dhcp_pid=$!
''')
replace('start_watchdog || stop \'early watchdog did not arm\'\nearly_watchdog=$!\n', '')
replace('''    "$bb" head -c "$size" < /dev/ttyGS0 | "$bb" gunzip -c | /bin/tb371fc-sparse "/tb371fc-images/$name.raw" ||
        stop "receive failed for $name"''', '''    if ! (set -o pipefail; /bin/tb371fc-ncm-receive "$size" ncm 2>/dev/kmsg |
        "$bb" gunzip -c | /bin/tb371fc-sparse "/tb371fc-images/$name.raw"); then
        abort_transfer "receive failed for $name"
    fi''')
replace('stop "hash mismatch for $name"', 'abort_transfer "hash mismatch for $name"')
start = init.index('read -r watchdog_comm < ')
end = init.index('exec /bin/tb371fc-android-guard handoff', start)
init = (init[:start] + '"$bb" kill "$dhcp_pid" 2>/dev/null || :\n'
        + 'wait "$dhcp_pid" 2>/dev/null || :\n'
        + "printf '<6>TB371FC_NATIVE_WATCHDOG_KERNEL\\n' > /dev/kmsg\n" + init[end:])
Path("init").write_text(init)
entries = (previous / "files").read_text()
entries += (
    "file /bin/tb371fc-ncm-receive receive-ncm 0755 0 0\n"
    "file /tb371fc-udhcpd.conf udhcpd.conf 0444 0 0\n"
)
Path("files").write_text(entries)
with Path("image-list").open("w") as listing:
    for line in (transport / "images.sha256").read_text().splitlines():
        digest, name = line.split()
        image = Path(name).stem
        size = (transport / (image + ".gz")).stat().st_size
        print(image, size, digest, file=listing)
PY

cat > udhcpd.conf <<'DHCP'
start 192.168.237.1
end 192.168.237.1
interface usb0
lease_file /dev/tb371fc-udhcpd.leases
pidfile /dev/tb371fc-udhcpd.pid
option subnet 255.255.255.252
option lease 900
DHCP

bash -n init
"$cpio" -t 0 files | gzip -n -9 > payload/initramfs.cpio.gz
cmdline=$(cat "$previous/payload/cmdline")
printf '%s %s\n' "$cmdline" 'qcom_wdt.arm_at_probe=1 watchdog.open_timeout=480 androidboot.selinux=permissive androidboot.tb371fc_usb_adb=1 printk.devkmsg=on loglevel=8 cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit trace_buf_size=32K ftrace_dump_on_oops sysctl.kernel.panic_on_rcu_stall=1' > payload/cmdline
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$PWD/transfer/tb371fc-android16-firststage.img
bash "$tianma/project/scripts/build-tb371fc-r108-recovery-load-check.sh" \
    --source-handoff --reboot-helper "$tianma/linux/tb371fc-reboot" \
    "$tianma/recovery/pinned-v37/kernel" \
    "$cloud/runs/recovery-package-20261128/input/recovery-a-full-rollback.img" \
    "$sysroot/usr/bin/busybox" "$cpio" "$mkbootimg" "$sysroot" "$PWD/payload" "$image"
python3 "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "payload/$name" "readback/$name"
done
(cd transfer; sha256sum tb371fc-android16-firststage.img > recovery.sha256)
cp payload/SHA256SUMS transfer/stage2.sha256
cp "$kernel/.config" transfer/kernel.config
cp "$transport/"{images.sha256,transport.sha256} image-list transfer/
cp payload/cmdline transfer/cmdline.txt
