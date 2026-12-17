# Diagnostic only. The independent reader checked the full images on this card.
sd_verify_host_sample()
{
    local sample_image sample_name sample_size matched name size offset digest actual
    sample_image=$1
    sample_name=$2
    sample_size=$("$bb" stat -c %s "$sample_image") || return 1
    matched=0
    while read -r name size offset digest; do
        [ "$name" = "$sample_name" ] || continue
        [ "$sample_size" = "$size" ] || return 1
        actual=$(
            set -o pipefail
            "$bb" dd if="$sample_image" bs=1048576 skip="$offset" count=1 2>/dev/null |
                "$bb" sha256sum
        ) || return 1
        [ "${actual%% *}" = "$digest" ] || return 1
        matched=$((matched + 1))
    done < /tb371fc-sd-samples
    [ "$matched" = 3 ] || return 1
    sd_report "host-verified $sample_name matched size and three on-card samples"
}
