sd_report_health()
{
    read -r uptime _ < /proc/uptime || uptime=unavailable
    wdt=/sys/class/watchdog/watchdog0
    timeleft=unavailable
    timeout=unavailable
    state=unavailable
    if [ -r "$wdt/timeleft" ]; then
        read -r timeleft < "$wdt/timeleft" 2>/dev/null || timeleft=unavailable
    fi
    if [ -r "$wdt/timeout" ]; then
        read -r timeout < "$wdt/timeout" 2>/dev/null || timeout=unavailable
    fi
    if [ -r "$wdt/state" ]; then
        read -r state < "$wdt/state" 2>/dev/null || state=unavailable
    fi
    mem=unavailable
    while read -r key value _; do
        if [ "$key" = MemAvailable: ]; then
            mem=$value
            break
        fi
    done < /proc/meminfo
    df=$("$bb" df -kP /tb371fc-images 2>/dev/null) || df=
    free_kib=unavailable
    if [ -n "$df" ]; then
        IFS=' ' read -r backing total_kib used_kib free_kib percent mountpoint <<EOF
${df##*'
'}
EOF
    fi
    read -r reads merged sectors _ < "/sys/class/block/$card/stat" || sectors=unavailable
    sd_report "health phase=$1 uptime=$uptime timeleft=$timeleft watchdog_timeout=$timeout watchdog_state=$state tmpfs_free_kib=$free_kib available_kib=$mem sd_sectors_read=$sectors"
}
