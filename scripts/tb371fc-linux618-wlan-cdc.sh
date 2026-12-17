#!/bin/busybox sh

bb=/bin/busybox
runtime=/test/wlan

wlan_start()
{
    /bin/tb371fc-pcie-probe --stdout || return 1
    if [ ! -d "$runtime" ]; then
        "$bb" tar -xzf /test/wlan.tar.gz -C / || return 1
    fi
    (cd /; "$bb" sha256sum -c "$runtime/SHA256SUMS") || return 1
    [ "$("$bb" uname -r)" = "$("$bb" cat "$runtime/kernel.release")" ] || return 1
    while read -r name; do
        case "$name" in ''|*[!A-Za-z0-9_.-]*) return 1 ;; esac
        "$bb" timeout -s KILL 12 "$bb" insmod "$runtime/modules/$name" 2>&1 || return 1
    done < "$runtime/modules.load"
}

wlan_status()
{
    "$bb" dmesg | "$bb" grep -Ei 'ath11k|qca6390|wlan|(^|[^[:alnum:]])mhi' | "$bb" tail -n 45
    for phy in /sys/class/ieee80211/phy*; do
        [ -d "$phy" ] && printf 'wiphy=%s\n' "${phy##*/}"
    done
    return 0
}

wlan_scan()
{
    iface=
    for path in /sys/class/net/*/phy80211; do
        [ -e "$path" ] || continue
        [ -z "$iface" ] || return 1
        iface=${path%/phy80211}
        iface=${iface##*/}
    done
    [ -n "$iface" ] || return 1
    "$bb" ip link set "$iface" up || return 1
    lib=$runtime/lib
    result=$runtime/scan
    "$bb" timeout -s KILL 25 "$lib/ld-linux-aarch64.so.1" --library-path "$lib" \
        "$runtime/iw" dev "$iface" scan > "$result" 2>&1
    status=$?
    # Keep nearby SSIDs and network addresses out of the serial evidence.
    "$bb" awk '/^BSS / {bss++} /freq: [0-9]+/ {if ($2 < 3000) lower++; else upper++}
        END {printf "BSS=%d band_2g=%d band_5g_or_higher=%d\n", bss, lower, upper}' "$result"
    "$bb" rm -f "$result"
    printf 'WLAN scan exit=%s\n' "$status"
    return "$status"
}

case "$1" in
    start) wlan_start ;;
    status) wlan_status ;;
    scan) wlan_scan ;;
    *) exit 2 ;;
esac
