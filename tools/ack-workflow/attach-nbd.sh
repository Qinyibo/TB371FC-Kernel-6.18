nbd_net()
{
    "$bb" nsenter -t "$nbd_ns_pid" -n "$@"
}

start_nbd_network()
{
    local parent_ns child_ns attempt
    read -r ncm_iface < "$ncm_function/ifname" || abort_transfer 'NCM interface is unavailable'
    parent_ns=$("$bb" readlink /proc/self/ns/net) || abort_transfer 'Cannot identify the Android network namespace'
    "$bb" unshare -n "$bb" sleep 86400 &
    nbd_ns_pid=$!
    for attempt in 1 2 3 4 5; do
        child_ns=$("$bb" readlink "/proc/$nbd_ns_pid/ns/net") || abort_transfer 'NCM network namespace did not start'
        [ "$child_ns" != "$parent_ns" ] && break
        "$bb" sleep 1
    done
    [ "$child_ns" != "$parent_ns" ] || abort_transfer 'NCM network namespace was not isolated'
    "$bb" ip link set dev "$ncm_iface" netns "$nbd_ns_pid" ||
        abort_transfer 'Could not move the NCM interface into its network namespace'
    nbd_net "$bb" ip addr add <LAN-IP>/30 dev "$ncm_iface" ||
        abort_transfer 'NCM address configuration failed'
    nbd_net "$bb" ip link set dev "$ncm_iface" up ||
        abort_transfer 'NCM interface could not be enabled'
    log "NCM interface $ncm_iface ready in dedicated network namespace"
}

attach_nbd()
{
    local index=$1 port=$2 size=$3 digest=$4
    local major minor node attempt sectors readonly sample
    node=/dev/nbd$index
    IFS=: read -r major minor < "/sys/class/block/nbd$index/dev" ||
        abort_transfer "missing nbd$index"
    "$bb" mknod -m 0600 "$node" b "$major" "$minor" ||
        abort_transfer "cannot create nbd$index"
    nbd_net /bin/tb371fc-nbd-attach "$node" "$port" "$size" 2>/dev/kmsg &
    local attach_pid=$!
    for attempt in 1 2 3 4 5 6 7 8 9 10; do
        read -r sectors < "/sys/class/block/nbd$index/size" || sectors=0
        [ "$sectors" = "$((size / 512))" ] && break
        kill -0 "$attach_pid" || abort_transfer "nbd$index client exited"
        "$bb" sleep 1
    done
    [ "$sectors" = "$((size / 512))" ] || abort_transfer "nbd$index not ready"
    read -r readonly < "/sys/class/block/nbd$index/ro"
    [ "$readonly" = 1 ] || abort_transfer "nbd$index is writable"
    sample=$( (set -o pipefail; "$bb" dd if="$node" bs=4096 count=1 2>/dev/kmsg |
        "$bb" sha256sum)) || abort_transfer "nbd$index sample read failed"
    [ "${sample%% *}" = "$digest" ] || abort_transfer "nbd$index sample hash mismatch"
    log "NBD read-only sample OK nbd$index bytes=$size"
}

stage_vendor()
{
    local digest=$1 image=/tb371fc-images/vendor.raw
    "$bb" timeout -s KILL 150 "$bb" dd if=/dev/nbd1 of="$image" bs=1048576 2>/dev/kmsg ||
        abort_transfer 'NBD vendor copy to RAM failed'
    /bin/tb371fc-nbd-attach --disconnect /dev/nbd1 2>/dev/kmsg ||
        abort_transfer 'Could not close the vendor NBD session'
    printf '%s  %s\n' "$digest" "$image" | "$bb" sha256sum -c - > /dev/kmsg 2>&1 ||
        abort_transfer 'RAM vendor hash mismatch'
    "$bb" losetup -r /dev/loop1 "$image" || abort_transfer 'RAM vendor loop failed'
    log 'Verified entire vendor image in RAM and closed the NBD session'
}
