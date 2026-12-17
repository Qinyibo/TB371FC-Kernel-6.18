#!/system/bin/sh
# TB371FC: status-only verification. No module loads, restart, playback or writes.
set -u
export LC_ALL=C
printf 'android_boot_completed=%s\n' "$(getprop sys.boot_completed)"
printf 'dtbo_idx=%s\n' "$(getprop ro.boot.dtbo_idx)"
p=/proc/device-tree/soc@0/remoteproc@17300000/status
[ -r "$p" ] || p=/sys/firmware/devicetree/base/soc@0/remoteproc@17300000/status
status=unavailable
[ ! -r "$p" ] || status=$(tr -d '\000' < "$p")
printf 'effective_adsp_dt_status=%s\n' "$status"
active=0
present=0
for name in /sys/class/remoteproc/remoteproc*/name; do
    [ -r "$name" ] || continue
    n=$(cat "$name")
    case "$n" in
        17300000*|*17300000*|adsp)
            present=1
            state=$(cat "${name%/name}/state" 2>/dev/null)
            printf 'adsp_remoteproc_name=%s\nadsp_remoteproc_state=%s\n' "$n" "$state"
            [ "$state" != running ] || active=1
            ;;
    esac
done
[ "$present" -ne 0 ] || printf 'adsp_remoteproc=absent\n'
for x in /sys/bus/aprbus/devices/aprsvc:service:4:*; do
    [ -e "$x" ] || continue
    printf 'adsp_apr_service=%s\n' "${x##*/}"
done
for s in /sys/class/udc/*/state; do
    [ ! -r "$s" ] || printf 'usb_udc_state=%s\n' "$(cat "$s")"
done
if [ -r /proc/asound/cards ]; then
    printf 'alsa_cards:\n'
    cat /proc/asound/cards
else
    printf 'alsa_cards=absent\n'
fi
if [ -r /proc/asound/pcm ]; then
    printf 'alsa_pcm:\n'
    cat /proc/asound/pcm
fi
printf 'audio_hal_init=%s\n' "$(getprop init.svc.vendor.audio-hal)"
service list | grep -E 'android\.hardware\.audio\.(core|effect)\.' || :
if command -v dmesg >/dev/null 2>&1; then
    dmesg 2>/dev/null | grep -Ei '17300000|tb371fc_adsp|adsp[.]mdt|qcom-q6v5-pas' | tail -n 32
fi
[ "$active" -eq 1 ]
