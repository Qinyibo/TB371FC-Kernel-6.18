sd_data_progress()
{
    while :; do
        bytes=$("$bb" stat -c %s "$1" 2>/dev/null) || bytes=0
        read -r reads merged sectors rest < "/sys/class/block/$card/stat" ||
            sectors=unavailable
        available=unavailable
        while read -r key value _; do
            if [ "$key" = MemAvailable: ]; then
                available=$value
                break
            fi
        done < /proc/meminfo
        sd_report "data progress raw_bytes=$bytes sd_sectors_read=$sectors available_kib=$available"
        "$bb" sleep 10
    done
}
sd_data_observer=sd_data_progress
