# Sourced by the USB-only initramfs after the physical storage guard.
usb_memory()
{
    read -r uptime _ < /proc/uptime || uptime=unknown
    available=$("$bb" awk '$1 == "MemAvailable:" {print $2}' /proc/meminfo)
    free=$("$bb" df -kP /tb371fc-images | "$bb" awk 'NR == 2 {print $4}')
    log "USB RAM phase=$1 uptime=$uptime available_kib=$available tmpfs_free_kib=$free"
}

stage_usb_image()
{
    local index=$1 port=$2 bytes=$3 sample=$4 digest=$5 file=$6
    attach_nbd "$index" "$port" "$bytes" "$sample"
    usb_memory "before-$file"
    "$bb" timeout -s KILL 150 "$bb" dd if="/dev/nbd$index" \
        of="/tb371fc-images/$file" bs=1048576 2>/dev/kmsg ||
        abort_transfer "USB RAM copy failed for $file"
    /bin/tb371fc-nbd-attach --disconnect "/dev/nbd$index" 2>/dev/kmsg ||
        abort_transfer "USB NBD disconnect failed for $file"
    printf '%s  %s\n' "$digest" "/tb371fc-images/$file" |
        "$bb" sha256sum -c - > /dev/kmsg 2>&1 ||
        abort_transfer "USB RAM hash mismatch for $file"
    usb_memory "verified-$file"
}

expand_usb_data()
{
    local gzip_bytes=$1 raw_bytes=$2 digest=$3
    local seed=/tb371fc-images/data.gz.nbd image=/tb371fc-images/data.raw
    "$bb" truncate -s "$gzip_bytes" "$seed" || abort_transfer 'Cannot strip NBD padding'
    (
        set -o pipefail
        "$bb" gunzip -c "$seed" | /bin/tb371fc-sparse "$image"
    ) || abort_transfer 'Cannot expand the USB data seed'
    "$bb" rm "$seed" || abort_transfer 'Cannot release the USB data seed'
    [ "$("$bb" stat -c %s "$image")" = "$raw_bytes" ] ||
        abort_transfer 'Unexpected uncompressed data size'
    printf '%s  %s\n' "$digest" "$image" | "$bb" sha256sum -c - > /dev/kmsg 2>&1 ||
        abort_transfer 'Expanded USB data SHA-256 mismatch'
    usb_memory data-ready
}
