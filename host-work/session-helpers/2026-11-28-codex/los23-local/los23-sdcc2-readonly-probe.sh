# Appended after the existing internal-block read-only guard and SD discovery.
sd_probe()
{
    sd_open_card || return 1
    read -r sectors < "/sys/class/block/$card/size" || return 1
    [ "$sectors" -ge 2048 ] || return 1
    for pass in first second; do
        digest=$(
            set -o pipefail
            "$bb" dd if=/dev/tb371fc-sd bs=65536 count=16 2>/dev/null | "$bb" sha256sum
        ) || return 1
        sd_report "sectors=$sectors read_only=1 pass=$pass first_1m_sha256=${digest%% *}"
        if [ "$pass" = first ]; then
            first_digest=$digest
        elif [ "$first_digest" != "$digest" ]; then
            return 1
        fi
    done
    sd_report 'SDCC2 read-only repeated 1 MiB read passed'
}

if ! sd_probe; then sd_report 'read-only probe incomplete'; fi
"$bb" dmesg | "$bb" grep -iE '8804000|sdhci|mmc[0-9]|mmcblk' | "$bb" tail -n 35 |
    while IFS= read -r message; do sd_report "$message"; done
"$bb" sleep 3
/bin/tb371fc-reboot
stop 'SD probe returned from reboot helper'
