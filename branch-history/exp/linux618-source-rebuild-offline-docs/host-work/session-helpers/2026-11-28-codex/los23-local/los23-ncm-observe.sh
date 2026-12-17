# Observe the receive pipeline while the RAM images are being loaded.
transfer_snapshot()
{
    "$bb" awk -v iface="$ncm_iface:" '
            FILENAME == "/proc/meminfo" && $1 ~ /^(MemTotal|MemFree|MemAvailable|Cached|Shmem|Slab|Dirty):$/ {
                printf "%s%s%s ", $1, $2, $3
            }
            FILENAME == "/proc/stat" && $1 == "ctxt" { printf "ctxt=%s ", $2 }
            FILENAME == "/proc/net/tcp" && $2 ~ /:0E84$/ {
                if ($4 == "06") time_wait++
                else printf "ncm_tcp_state=%s ncm_tcp_queue=%s ", $4, $5
            }
            FILENAME == "/proc/net/dev" && $1 == iface {
                printf "rx_bytes=%s rx_errors=%s rx_dropped=%s ", $2, $4, $5
            }
            END { printf "tcp_time_wait=%d\n", time_wait }
    ' /proc/meminfo /proc/stat /proc/net/tcp /proc/net/dev | while IFS= read -r snapshot; do
        printf '<6>TB371FC_NATIVE_NCM_OBSERVE phase=%s %s\n' "$1" "$snapshot" > /dev/kmsg
    done
}

transfer_checkpoint()
{
    transfer_snapshot "$1"
    "$bb" df -k /tb371fc-images | while IFS= read -r stat; do
        printf '<6>TB371FC_NATIVE_NCM_TMPFS phase=%s %s\n' "$1" "$stat" > /dev/kmsg
    done
    "$bb" dmesg | "$bb" tail -n 30 |
        "$bb" grep -iE 'dwc3|cdc_ncm|arm-smmu|iommu|page allocation failure|out of memory|enospc' |
        "$bb" grep -v 'TB371FC_NATIVE_NCM_' | while IFS= read -r message; do
            printf '<6>TB371FC_NATIVE_NCM_KERNEL phase=%s %s\n' "$1" "$message" > /dev/kmsg
        done
}

observe_transfer()
{
    while :; do
        transfer_snapshot periodic
        "$bb" sleep 5
    done
}
transfer_checkpoint before-first
observe_transfer &
transfer_observer=$!
