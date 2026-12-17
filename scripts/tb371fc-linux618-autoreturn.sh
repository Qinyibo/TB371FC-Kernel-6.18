# Sourced by the Stage-2 initializer only.
deadline=/dev/tb371fc-deadline
serial=/dev/ttyGS0
. /bin/tb371fc-modules
display_cdc=/bin/tb371fc-display-cdc
if [ -r "$display_cdc" ]; then
    . "$display_cdc"
fi

boot_seconds()
{
    read -r uptime remainder < /proc/uptime || return 1
    printf '%s\n' "${uptime%%.*}"
}

refresh_deadline()
{
    now=$(boot_seconds) || return 1
    printf '%s\n' "$((now + 120))" > "$deadline.next" && "$bb" mv "$deadline.next" "$deadline"
}

restart_board()
{
    mode=$1
    log "auto-return: restarting ($mode)"
    # A trusted Stage-2 command line and the exact reboot-mode property are
    # required before attempting a firmware-specific reboot.
    pon=/sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@0/pon@800
    if [ "$mode" = bootloader ] && "$bb" grep -qw 'tb371fc.pon-bootloader=1' /proc/cmdline &&
       [ -r "$pon/mode-bootloader" ]; then
        /bin/tb371fc-reboot
    fi
    "$bb" reboot -f
}

start_autoreturn()
{
    refresh_deadline || return 1
    (
        while "$bb" sleep 2; do
            now=$(boot_seconds) || break
            read -r until < "$deadline" || break
            [ "$now" -lt "$until" ] || break
        done
        restart_board bootloader
    ) &
}

start_watchdog()
{
    if read -r number < /sys/class/watchdog/watchdog0/dev; then
        major=${number%:*}
        minor=${number#*:}
        case "$major" in ''|*[!0-9]*) return 1 ;; esac
        case "$minor" in ''|*[!0-9]*) return 1 ;; esac
        if [ -c /dev/watchdog0 ] || "$bb" mknod -m 0600 /dev/watchdog0 c "$major" "$minor"; then
            "$bb" watchdog -F -T 25 -t 3 /dev/watchdog0 &
            "$bb" sleep 1
            if read -r watchdog_state < /sys/class/watchdog/watchdog0/state &&
                [ "$watchdog_state" = active ]; then
                log 'hardware watchdog armed'
                return 0
            fi
        fi
    fi
    log 'hardware watchdog unavailable'
}

read_boot_head()
{
    selected=
    for entry in /sys/class/block/sd*[0-9]; do
        [ -f "$entry/partition" ] || continue
        "$bb" grep -Fxq 'PARTNAME=boot_a' "$entry/uevent" || continue
        [ -z "$selected" ] || return 1
        selected=$entry
    done
    [ -n "$selected" ] || return 1
    read -r number < "$selected/dev" || return 1
    major=${number%:*}
    minor=${number#*:}
    case "$major" in ''|*[!0-9]*) return 1 ;; esac
    case "$minor" in ''|*[!0-9]*) return 1 ;; esac
    node=/dev/tb371fc-readonly
    head=/dev/tb371fc-head
    "$bb" rm -f "$node" "$head" || return 1
    "$bb" mknod -m 0400 "$node" b "$major" "$minor" || return 1
    "$bb" dd if="$node" of="$head" bs=4096 count=1 2>/dev/null || return 1
    [ "$("$bb" wc -c < "$head")" -eq 4096 ] || return 1
    digest=$("$bb" sha256sum "$head") || return 1
    printf 'TB371FC BLOCK_READ boot_a offset=0 bytes=4096 sha256=%s\n' "${digest%% *}"
    "$bb" rm -f "$node" "$head"
}

diagnostic_reply()
{
    case "$1" in
        keepalive) printf 'TB371FC OK keepalive\n' ;;
        'shell uname') "$bb" uname -a ;;
        'shell dmesg') "$bb" dmesg ;;
        'shell cpu') "$bb" cat /sys/devices/system/cpu/online ;;
        'shell iomem') "$bb" cat /proc/iomem ;;
        'shell fdt') "$bb" base64 /sys/firmware/fdt ;;
        'shell lsmod') "$bb" cat /proc/modules ;;
        'gpu probe'|'gpu render')
            if [ -x /bin/tb371fc-adreno-cdc ] && refresh_deadline && /bin/tb371fc-adreno-cdc "${1#gpu }"; then
                printf 'TB371FC OK gpu\n'
            else
                printf 'TB371FC ERROR gpu command\n'
            fi
            ;;
        'pcie status')
            if [ -x /bin/tb371fc-pcie-probe ] && refresh_deadline && /bin/tb371fc-pcie-probe --stdout; then
                printf 'TB371FC OK pcie\n'
            else
                printf 'TB371FC ERROR pcie endpoint unavailable\n'
            fi
            ;;
        'wlan start'|'wlan status'|'wlan scan')
            if [ -x /bin/tb371fc-wlan-cdc ] && refresh_deadline && /bin/tb371fc-wlan-cdc "${1#wlan }"; then
                printf 'TB371FC OK wlan\n'
            else
                printf 'TB371FC ERROR wlan command\n'
            fi
            ;;
        'touch status'|'touch sample')
            if [ -x /bin/tb371fc-touch-cdc ] && refresh_deadline && /bin/tb371fc-touch-cdc "${1#touch }"; then
                printf 'TB371FC OK touch\n'
            else
                printf 'TB371FC ERROR touch command\n'
            fi
            ;;
        'shell display'|'display pattern'|'display brightness low'|'display brightness high'|'display brightness restore')
            if [ -r "$display_cdc" ] && refresh_deadline && display_command "$1"; then
                printf 'TB371FC OK display\n'
            else
                printf 'TB371FC ERROR display command\n'
            fi
            ;;
        'read-head boot_a') read_boot_head || printf 'TB371FC ERROR block read\n' ;;
        module-*)
            if module_command "$1" && refresh_deadline; then
                printf 'TB371FC OK module\n'
            else
                printf 'TB371FC ERROR module command\n'
            fi
            ;;
        *) printf 'TB371FC ERROR unsupported command\n' ;;
    esac
    printf 'TB371FC REPLY END\n'
}

serve_diagnostics()
{
    "$bb" stty -F "$serial" raw -echo || log 'CDC termios setup failed'
    report > /dev/tb371fc-report
    "$bb" timeout -s KILL 25 "$bb" sh -c \
        'exec /bin/busybox cat /dev/tb371fc-report > /dev/ttyGS0' || return 1
    while read -r state < "$udc/state" && [ "$state" = configured ]; do
        line=$("$bb" timeout -s KILL 5 "$bb" sh -c \
            'IFS= read -r request < /dev/ttyGS0 && printf "%s" "$request"') || continue
        case "$line" in
            'reboot bootloader') restart_board bootloader ;;
            reboot) restart_board normal ;;
            keepalive|'shell uname'|'shell dmesg'|'shell cpu'|'shell iomem'|'shell fdt'|'shell lsmod'|'read-head boot_a')
                refresh_deadline || return 1 ;;
        esac
        diagnostic_reply "$line" > /dev/tb371fc-reply
        "$bb" timeout -s KILL 15 "$bb" sh -c \
            'exec /bin/busybox cat /dev/tb371fc-reply > /dev/ttyGS0' || return 1
    done
}
