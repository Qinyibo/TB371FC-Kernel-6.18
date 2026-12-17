#!/usr/bin/env bash
set -euo pipefail
workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
project=$workspace/work/TB371FC-continue
los=$workspace/work/TB371FC-android-continue
base=/var/tmp/tb371fc-los23-local-20261128
input=/var/tmp/tb371fc-adreno-20261128-ubuntu
carrier=/var/tmp/tb371fc-overnight-20261128
backup=${TB371FC_ROLLBACK:?set the WSL path to the verified OEM recovery backup}
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
tag=${1:?candidate tag}
mode=${2:-pack}
run=$base/$tag
candidate=$workspace/outputs/tb371fc-linux618-android16/$tag
payload=$run/payload
transport=${TB371FC_ANDROID_TRANSPORT:-$base/transport}
kernel=${TB371FC_ANDROID_KERNEL:-$base/kernel}
watchdog=${TB371FC_ANDROID_WATCHDOG:-handoff}
board_dtb=${TB371FC_ANDROID_BOARD_DTB:-$input/recovery-r4/payload/board.dtb}
if [ -z "${TB371FC_ANDROID_WATCHDOG:-}" ] && [ "${TB371FC_KEEP_EARLY_WATCHDOG:-0}" = 1 ]; then
    watchdog=retain
fi
watchdog_open_timeout=${TB371FC_WATCHDOG_OPEN_TIMEOUT:-480}
case $watchdog_open_timeout in
    480|1120) ;;
    *) printf 'Unsupported boot watchdog timeout: %s\n' "$watchdog_open_timeout" >&2; exit 2 ;;
esac
debug=${TB371FC_ANDROID_DEBUG:-0}
nmi=${TB371FC_DIAG_NMI:-0}
case $nmi in 0|1) ;; *) printf 'TB371FC_DIAG_NMI must be 0 or 1\n' >&2; exit 2 ;; esac
nmi_threshold=${TB371FC_DIAG_NMI_THRESHOLD:-}
case $nmi_threshold in
    ''|[1-9]|[1-5][0-9]|60) ;;
    *) printf 'Invalid NMI watchdog threshold\n' >&2; exit 2 ;;
esac
cpufreq_report=${TB371FC_DIAG_CPUFREQ_REPORT:-0}
case $cpufreq_report in
    0|1) ;;
    *) printf 'TB371FC_DIAG_CPUFREQ_REPORT must be 0 or 1\n' >&2; exit 2 ;;
esac
cpio_gen=$input/m2-adreno/out/usr/gen_init_cpio
helper_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
install -d "$payload" "$candidate"
cd "$run"
if [ "$mode" = prepare ] || [ "$mode" = prepare-stream ] || [ "$mode" = prepare-ncm ]; then
    for name in start-native.sh guard.c sparse.c fstab.first test-009.patch; do
        sed 's/\r$//' "$los/scripts/los23/native/$name" > "$name"
    done
    patch -p1 < test-009.patch
    if [ "$mode" != prepare ]; then
        patch --fuzz=0 -p1 < "$helper_dir/los23-cdc-idle.patch"
    fi
    if [ "$mode" = prepare-ncm ]; then
        cp -- "$helper_dir/los23-ncm-gadget.sh" ncm-gadget.sh
    fi
    cp -- "$helper_dir/diag/los23-diag-beacon.sh" diag-beacon.sh
    python3 - "$project/scripts/tb371fc-linux618-diagnostic-init.sh" "$mode" "$watchdog" "$nmi" "$cpufreq_report" <<'PY'
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_text()
functions = source[:source.index("report()\n")]
mounts = source[source.index("log 'entered initramfs'"):source.index('if [ -r "$autoreturn" ]; then\n    start_autoreturn')]
gadget = source[source.index('"$bb" mount -t configfs'):source.index("while :; do\n    if read -r state")]
native = Path("start-native.sh").read_text()
ready = "[ -e /dev/tb371fc-relay-ready ] || stop 'CDC relay did not start'\n"
detach = "\"$bb\" umount -l /tb371fc-images || stop 'RAM image mount detach failed'\n"
if native.count(ready) != 1 or native.count(detach) != 1:
    raise ValueError("Missing early probe insertion point")
if sys.argv[4] == "1":
    probe = '''tb371fc_nmi_probe() {
    read -r cpus < /sys/devices/system/cpu/online || cpus=unavailable
    state=$("$bb" cat /proc/sys/kernel/nmi_watchdog 2>/dev/null) || state=unavailable
    threshold=$("$bb" cat /proc/sys/kernel/watchdog_thresh 2>/dev/null) || threshold=unavailable
    printf '<6>TB371FC_NATIVE_NMI %s cpus=%s nmi_watchdog=%s watchdog_thresh=%s\\n' \
        "$1" "$cpus" "$state" "$threshold" > /dev/kmsg
    "$bb" grep -iE 'arm-pmu|nmi|backtrace interrupts' /proc/interrupts |
    while IFS= read -r line; do
        printf '<6>TB371FC_NATIVE_NMI %s %s\\n' "$1" "$line" > /dev/kmsg
    done
}
"$bb" dmesg | "$bb" grep -iE 'Pseudo-NMIs|NMI watchdog|hw perfevents|arm-pmu' |
while IFS= read -r line; do
    printf '<6>TB371FC_NATIVE_NMI kernel %s\\n' "$line" > /dev/kmsg
done
tb371fc_nmi_probe before-transfer
'''
    native = native.replace(ready, ready + probe).replace(detach, detach + "tb371fc_nmi_probe after-transfer\n")
if sys.argv[5] == "1":
    probe = '''tb371fc_cpufreq_probe() {
    read -r cpus < /sys/devices/system/cpu/online || cpus=unavailable
    printf '<6>TB371FC_NATIVE_CPUFREQ %s online=%s\\n' "$1" "$cpus" > /dev/kmsg
    for policy in 0 4 7; do
        directory=/sys/devices/system/cpu/cpufreq/policy$policy
        if [ -r "$directory/scaling_driver" ]; then
            read -r driver < "$directory/scaling_driver" || driver=unavailable
            read -r related < "$directory/related_cpus" || related=unavailable
            printf '<6>TB371FC_NATIVE_CPUFREQ %s policy%s driver=%s related=%s\\n' \
                "$1" "$policy" "$driver" "$related" > /dev/kmsg
        else
            printf '<6>TB371FC_NATIVE_CPUFREQ %s policy%s unavailable\\n' "$1" "$policy" > /dev/kmsg
        fi
    done
    "$bb" dmesg | "$bb" grep -iE 'qcom-cpufreq-hw:|osm-l3:|epss-l3|icc paths' |
    while IFS= read -r line; do
        printf '<6>TB371FC_NATIVE_CPUFREQ %s %s\\n' "$1" "$line" > /dev/kmsg
    done
}
tb371fc_cpufreq_probe before-transfer
'''
    native = native.replace(ready, ready + probe).replace(detach, detach + "tb371fc_cpufreq_probe after-transfer\n")
if sys.argv[3] in ("retain", "kernel"):
    release, marker = native.rsplit('read -r watchdog_comm < ', 1)
    handoff = marker.split("exec /bin/tb371fc-android-guard handoff", 1)[1]
    state = "RETAINED"
    if sys.argv[3] == "kernel":
        early_start = "start_watchdog || stop 'early watchdog did not arm'\nearly_watchdog=$!\n"
        if release.count(early_start) != 1:
            raise ValueError("Missing expected early watchdog startup")
        release = release.replace(early_start, "")
        state = "KERNEL"
    native = release + f"printf '<6>TB371FC_NATIVE_WATCHDOG_{state}\\n' > /dev/kmsg\nexec /bin/tb371fc-android-guard handoff" + handoff
elif sys.argv[3] != "handoff":
    raise ValueError("TB371FC_ANDROID_WATCHDOG must be handoff, retain, or kernel")
if sys.argv[2] == "prepare-ncm":
    anchor = 'write_attribute "$gadget/UDC"'
    before, after = gadget.split(anchor, 1)
    ncm = Path("ncm-gadget.sh").read_text()
    gadget = before + ncm + anchor + after
    gadget += '''read -r ncm_iface < "$ncm_function/ifname" || abort_transfer 'NCM interface is unavailable'
"$bb" ip addr add 192.168.237.2/30 dev "$ncm_iface" || abort_transfer 'NCM address configuration failed'
"$bb" ip link set "$ncm_iface" up || abort_transfer 'NCM interface could not be enabled'
'''
    native = native.replace('/bin/tb371fc-cdc-receive "$size" < /dev/ttyGS0', '/bin/tb371fc-cdc-receive "$size" ncm')
    head, tail = native.split("while :; do\n", 1)
    native = head + gadget + "while :; do\n" + tail
else:
    native = gadget + native
Path("init").write_text(functions + mounts + native)
PY
    bash -n init
    printf '%s\n' "$watchdog" > watchdog-mode
    printf '%s\n' "$nmi" > nmi-mode
    printf '%s\n' "$cpufreq_report" > cpufreq-report-mode
    compiler=(aarch64-linux-gnu-gcc -static -s -O2 -Wall -Wextra -Werror)
    "${compiler[@]}" sparse.c -o receive-sparse
    "${compiler[@]}" guard.c -o guard
    if [ "$mode" != prepare ]; then
        "${compiler[@]}" "$helper_dir/tb371fc-cdc-receive.c" -o receive-cdc
    fi
    exit
fi
test "$mode" = pack
if [ -r nmi-mode ]; then test "$(cat nmi-mode)" = "$nmi"; else test "$nmi" = 0; fi
if [ -r cpufreq-report-mode ]; then
    test "$(cat cpufreq-report-mode)" = "$cpufreq_report"
else
    test "$cpufreq_report" = 0
fi
if [ -r watchdog-mode ]; then
    test "$(cat watchdog-mode)" = "$watchdog"
else
    test "$watchdog" = handoff
fi
if [ "$kernel" = "$base/kernel" ]; then
    sha256sum -c "$base/kernel.sha256"
else
    (cd "$kernel"; sha256sum -c android-image.sha256)
fi
test -s "$transport/transport.sizes"
(cd "$transport"; sha256sum -c transport.sha256)
python3 - "$transport" "${TB371FC_ANDROID_IMAGE_ORDER:-}" <<'PY'
from pathlib import Path
import sys

transport = Path(sys.argv[1])
sizes = {}
for row in (transport / "transport.sizes").read_text().splitlines():
    size, filename = row.split()
    if filename.endswith(".gz"):
        sizes[Path(filename).stem] = int(size)
digests = {}
for row in (transport / "images.sha256").read_text().splitlines():
    digest, filename = row.split()
    name = Path(filename).stem
    if name in digests:
        raise ValueError(f"Duplicate image digest: {name}")
    digests[name] = digest
order = sys.argv[2].split() if sys.argv[2] else list(digests)
if len(order) != len(digests) or set(order) != set(digests):
    raise ValueError("Image order must list each input exactly once")
with Path("image-list").open("w") as listing:
    for name in order:
        digest = digests[name]
        listing.write(f"{name} {sizes[name]} {digest}\n")
PY
cat > files <<LIST
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /system 0755 0 0
dir /vendor 0755 0 0
dir /mnt 0755 0 0
dir /metadata 0755 0 0
dir /tb371fc-images 0700 0 0
dir /debug_ramdisk 0755 0 0
dir /second_stage_resources 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/kmsg 0600 0 0 c 1 11
nod /dev/null 0666 0 0 c 1 3
nod /dev/loop0 0600 0 0 b 7 0
nod /dev/loop1 0600 0 0 b 7 1
nod /dev/loop2 0600 0 0 b 7 2
file /init init 0755 0 0
file /android-init $base/sdk/init 0755 0 0
file /bin/busybox $carrier/probe-base/s1/bin/busybox 0755 0 0
file /bin/tb371fc-reboot $input/m2-adreno/tb371fc-reboot 0755 0 0
file /bin/tb371fc-autoreturn $project/scripts/tb371fc-linux618-autoreturn.sh 0644 0 0
file /bin/tb371fc-modules $project/scripts/tb371fc-linux618-modules.sh 0644 0 0
file /bin/tb371fc-android-guard guard 0755 0 0
file /bin/tb371fc-sparse receive-sparse 0755 0 0
file /tb371fc-image-list image-list 0444 0 0
file /fstab.tb371fc fstab.first 0444 0 0
LIST
if [ -f diag-beacon.sh ]; then
    printf 'file /bin/los23-diag-beacon.sh diag-beacon.sh 0755 0 0\n' >> files
fi
if [ -x receive-cdc ]; then
    printf 'file /bin/tb371fc-cdc-receive receive-cdc 0755 0 0\n' >> files
fi
firmware=$input/recovery-r4/readback/stage2/lib/firmware
for path in lib lib/firmware lib/firmware/qcom lib/firmware/qcom/sm8250 lib/firmware/qcom/sm8250/lenovo lib/firmware/qcom/sm8250/lenovo/tb371fc; do
    printf 'dir /%s 0755 0 0\n' "$path" >> files
done
while IFS= read -r file; do
    printf 'file /lib/firmware/%s %s 0644 0 0\n' "${file#"$firmware/"}" "$file" >> files
done < <(find "$firmware" -type f | LC_ALL=C sort)
if [ -x set-watchdog-pretimeout ]; then
    printf 'file /bin/tb371fc-set-watchdog-pretimeout set-watchdog-pretimeout 0755 0 0\n' >> files
fi
if [ -f sdhci-msm.ko ]; then
    printf 'file /bin/sdhci-msm.ko sdhci-msm.ko 0644 0 0\n' >> files
fi
if [ -f sd-export-identity ]; then
    printf 'file /tb371fc-sd-export-identity sd-export-identity 0444 0 0\n' >> files
fi
if [ -f ncm-chunks ]; then
    printf 'file /tb371fc-ncm-chunks ncm-chunks 0444 0 0\n' >> files
fi
if [ -f sd-samples ]; then
    printf 'file /tb371fc-sd-samples sd-samples 0444 0 0\n' >> files
fi
if [ -f tb371fc-ktz8866.ko ] && [ -f panel-novatek-nt36523.ko ]; then
    printf 'file /bin/tb371fc-ktz8866.ko tb371fc-ktz8866.ko 0644 0 0\n' >> files
    printf 'file /bin/panel-novatek-nt36523.ko panel-novatek-nt36523.ko 0644 0 0\n' >> files
fi
"$cpio_gen" -t 0 files | gzip -n -9 > "$payload/initramfs.cpio.gz"
cp -- "$kernel/arch/arm64/boot/Image" "$payload/Image"
cp -- "$board_dtb" "$payload/board.dtb"
cp -- "$input/m2-adreno/memory-audit.json" "$payload/"
cmdline='console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect clk_ignore_unused panic=10 console=ttyGS0 androidboot.verifiedbootstate=orange lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf tb371fc.pon-bootloader=1 androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.slot_suffix=_a'
case $watchdog in
    kernel)
        test "$kernel" != "$base/kernel"
        grep -Fxq 'CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y' "$kernel/.config"
        cmdline+=" qcom_wdt.arm_at_probe=1 watchdog.open_timeout=$watchdog_open_timeout"
        ;;
esac
case $debug in
    0) ;;
    1) cmdline+=' androidboot.selinux=permissive androidboot.tb371fc_usb_adb=1 printk.devkmsg=on loglevel=8' ;;
    *) printf 'TB371FC_ANDROID_DEBUG must be 0 or 1\n' >&2; exit 2 ;;
esac
case ${TB371FC_DIAG_CPUIDLE_OFF:-0} in
    0) ;;
    1) cmdline+=' cpuidle.off=1' ;;
    *) printf 'TB371FC_DIAG_CPUIDLE_OFF must be 0 or 1\n' >&2; exit 2 ;;
esac
case ${TB371FC_DIAG_CPUFREQ_OFF:-0} in
    0) ;;
    1) cmdline+=' cpufreq.off=1' ;;
    *) printf 'TB371FC_DIAG_CPUFREQ_OFF must be 0 or 1\n' >&2; exit 2 ;;
esac
case ${TB371FC_DIAG_NOHZ_OFF:-0} in
    0) ;;
    1) cmdline+=' nohz=off' ;;
    *) printf 'TB371FC_DIAG_NOHZ_OFF must be 0 or 1\n' >&2; exit 2 ;;
esac
case ${TB371FC_DIAG_MAXCPUS:-} in
    '') ;;
    [1-8]) cmdline+=" maxcpus=$TB371FC_DIAG_MAXCPUS" ;;
    *) printf 'TB371FC_DIAG_MAXCPUS must be between 1 and 8\n' >&2; exit 2 ;;
esac
if [ "$nmi" = 1 ]; then
    grep -Fxq 'CONFIG_ARM64_PSEUDO_NMI=y' "$kernel/.config"
    grep -Fxq 'CONFIG_HARDLOCKUP_DETECTOR_PERF=y' "$kernel/.config"
    cmdline+=' irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1'
    if [ -n "$nmi_threshold" ]; then cmdline+=" watchdog_thresh=$nmi_threshold"; fi
else
    test -z "$nmi_threshold"
fi
case ${TB371FC_DIAG_CSD:-0} in
    0) ;;
    1)
        grep -Fxq 'CONFIG_CSD_LOCK_WAIT_DEBUG=y' "$kernel/.config"
        cmdline+=' csdlock_debug=1'
        ;;
    *) printf 'TB371FC_DIAG_CSD must be 0 or 1\n' >&2; exit 2 ;;
esac
case ${TB371FC_DIAG_IPI_TRACE:-0} in
    0) ;;
    1)
        grep -Fxq 'CONFIG_EVENT_TRACING=y' "$kernel/.config"
        grep -Fxq 'CONFIG_RCU_STALL_COMMON=y' "$kernel/.config"
        cmdline+=' trace_event=ipi:ipi_raise,ipi:ipi_entry,csd:csd_queue_cpu,csd:csd_function_entry,csd:csd_function_exit trace_buf_size=32K ftrace_dump_on_oops sysctl.kernel.panic_on_rcu_stall=1'
        ;;
    *) printf 'TB371FC_DIAG_IPI_TRACE must be 0 or 1\n' >&2; exit 2 ;;
esac
if [ "${TB371FC_ANDROID_NCM_FIXTURE:-0}" = 1 ]; then
    cmdline+=' tb371fc.ncm_fixture=1'
fi
printf '%s\n' "$cmdline" > "$payload/cmdline"
(cd "$payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
image=$run/tb371fc-android16-firststage.img
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
bash "$project/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$input/m2-adreno/tb371fc-reboot" \
    "$carrier/r108-v37/out/arch/arm64/boot/Image" "$backup" "$carrier/probe-base/s1/bin/busybox" \
    "$cpio_gen" "$mkbootimg" "$kexec" "$payload" "$image"
python3 "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp -- "$payload/$name" "readback/$name"
done
gzip -dc readback/initramfs.cpio.gz | cpio --quiet -it > readback/stage2-files
for name in init android-init bin/tb371fc-autoreturn bin/tb371fc-modules bin/tb371fc-android-guard bin/tb371fc-sparse; do
    grep -Fx "$name" readback/stage2-files
done
if [ -x receive-cdc ]; then
    grep -Fx bin/tb371fc-cdc-receive readback/stage2-files
fi
cp -- "$image" "$candidate/"
(cd "$candidate"; sha256sum "${image##*/}" > recovery.sha256; cat recovery.sha256)
cp -- "$payload/SHA256SUMS" "$candidate/stage2.sha256"
cp -- "$kernel/.config" "$candidate/kernel.config"
cp -- "$payload/cmdline" "$candidate/cmdline.txt"
cp -- "$transport/images.sha256" "$transport/transport.sha256" image-list "$candidate/"
