sd_report()
{
    printf '<6>TB371FC_NATIVE_SD %s\n' "$*" > /dev/kmsg
}

sd_open_card()
{
    "$bb" insmod /bin/sdhci-msm.ko 2>/dev/kmsg || {
        sd_report 'module load failed'
        return 1
    }
    remaining=25
    card=
    while [ "$remaining" -gt 0 ]; do
        for entry in /sys/class/block/mmcblk*; do
            name=${entry##*/}
            [ ! -e "$entry/partition" ] || continue
            [ -r "$entry/device/type" ] || continue
            read -r card_type < "$entry/device/type" || continue
            [ "$card_type" = SD ] || continue
            physical=$("$bb" readlink -f "$entry") || continue
            case "$physical" in
                */8804000.mmc/*) ;;
                *) continue ;;
            esac
            [ -z "$card" ] || return 1
            card=$name
        done
        [ -z "$card" ] || break
        "$bb" sleep 1
        remaining=$((remaining - 1))
    done
    if [ -z "$card" ]; then
        sd_report 'no SD card detected by SDCC2 within 25 seconds'
        return 1
    fi
    sd_make_readonly_node "/sys/class/block/$card" /dev/tb371fc-sd
}

sd_make_readonly_node()
{
    IFS=: read -r major minor < "$1/dev" || return 1
    "$bb" mknod -m 0400 "$2" b "$major" "$minor" || return 1
    "$bb" blockdev --setro "$2" || return 1
    [ "$("$bb" blockdev --getro "$2")" = 1 ]
}
