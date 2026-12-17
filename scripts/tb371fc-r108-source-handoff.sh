#!/bin/busybox sh

bb=/bin/busybox
loaded=/sys/kernel/kexec_loaded
gadget=/sys/kernel/config/usb_gadget/tb371fc-diag

report()
{
    printf '<6>TB371FC R108 source handoff: %s\n' "$*" > /dev/kmsg
}

cancel_after_load()
{
    report "$*"
    if ! /sbin/kexec -u || ! read -r status < "$loaded" || [ "$status" != 0 ]; then
        report 'kexec unload was not confirmed'
    fi
    exit 1
}

count=30
while [ "$count" -gt 0 ] && [ ! -r "$loaded" ]; do
    "$bb" sleep 1
    count=$((count - 1))
done
read -r state < "$loaded" && [ "$state" = 0 ] || exit 1
read -r online < /sys/devices/system/cpu/online && [ "$online" = 0 ] || exit 1
"$bb" grep -Eq '(^| )watchdog_v2\.enable=0( |$)' /proc/cmdline || exit 1
for watchdog in /sys/bus/platform/drivers/msm_watchdog/*/disable; do
    if [ -e "$watchdog" ]; then
        report 'MSM apps watchdog is bound'
        exit 1
    fi
done
wlan=$("$bb" tr -d '\000' < /sys/firmware/devicetree/base/soc/qcom,cnss-qca6390@b0000000/status)
if [ "$wlan" != disabled ] || [ -e /sys/bus/platform/drivers/cnss2/b0000000.qcom,cnss-qca6390 ]; then
    report 'Stage-1 CNSS disable could not be confirmed'
    exit 1
fi

cd /payload || exit 1
"$bb" sha256sum -c SHA256SUMS >/dev/null && IFS= read -r cmdline < cmdline || exit 1
if ! /sbin/kexec -c -l --mem-min=0xa4000000 --mem-max=0xae1fffff ./Image \
    --dtb=./board.dtb --initrd=./initramfs.cpio.gz --append="$cmdline"; then
    report '6.18 kexec load failed'
    exit 1
fi
read -r state < "$loaded" && [ "$state" = 1 ] || cancel_after_load 'kexec load was not confirmed'
report '6.18 diagnostic kexec_loaded=1'

count=45
while [ "$count" -gt 0 ]; do
    if read -r udc < "$gadget/UDC" 2>/dev/null; then
        case "$udc" in
            a600000.*)
                if [ -c /dev/ttyGS0 ] && read -r usb_state < "/sys/class/udc/$udc/state" &&
                    [ "$usb_state" = configured ]; then
                    break
                fi
                ;;
        esac
    fi
    "$bb" sleep 1
    count=$((count - 1))
done
[ "$count" -gt 0 ] || cancel_after_load 'CDC ACM did not become ready'
report '6.18 handoff ready: waiting for one host trigger'
token=$("$bb" timeout -s KILL 70 "$bb" sh -c 'IFS= read -r line < /dev/ttyGS0 && printf "%s" "$line"') || token=
case "$token" in
    TB371FC-LINUX618) ;;
    TB371FC-FASTBOOT)
        if [ -x /bin/tb371fc-reboot ]; then
            report '6.18 handoff cancelled: rebooting to bootloader'
            /sbin/kexec -u || :
            /bin/tb371fc-reboot
        fi
        cancel_after_load '6.18 fastboot escape unavailable'
        ;;
    *)
        if [ -x /bin/tb371fc-reboot ]; then
            report '6.18 handoff trigger was not received: rebooting to bootloader'
            /sbin/kexec -u || :
            /bin/tb371fc-reboot
        fi
        cancel_after_load '6.18 handoff trigger was not received'
        ;;
esac
report '6.18 handoff armed: kernel shutdown without explicit UDC unbind'
"$bb" sleep 12
read -r uptime rest < /proc/uptime
report "6.18 kexec -e invoking: uptime=$uptime online=$online"
/sbin/kexec -e
result=$?
cancel_after_load "6.18 kexec -e returned unexpectedly, status=$result"
