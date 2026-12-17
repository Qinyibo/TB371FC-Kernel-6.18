# Sourced by the USB-only initramfs after stage-usb-only.sh.
stage_usb_system()
{
    local index=$1 port=$2 bytes=$3 sample=$4 digest=$5 file=$6
    local path=/tb371fc-images/$file partial observed
    partial=$path.part

    attach_nbd "$index" "$port" "$bytes" "$sample"
    usb_memory "before-$file"
    observed=$(
        set -o pipefail || exit 1
        "$bb" timeout -s KILL 150 "$bb" dd if="/dev/nbd$index" bs=1048576 2>/dev/kmsg |
            "$bb" tee "$partial" |
            "$bb" sha256sum
    ) || abort_transfer 'USB system stream or hash failed'
    /bin/tb371fc-nbd-attach --disconnect "/dev/nbd$index" 2>/dev/kmsg ||
        abort_transfer 'USB system NBD disconnect failed'

    [ "$("$bb" stat -c %s "$partial")" = "$bytes" ] ||
        abort_transfer 'USB system length mismatch'
    [ "${observed%% *}" = "$digest" ] ||
        abort_transfer 'USB system stream SHA-256 mismatch'
    "$bb" mv -- "$partial" "$path" || abort_transfer 'Cannot install verified USB system'
    log "USB system stream SHA-256 verified ($bytes bytes)"
    usb_memory "verified-$file"
}
