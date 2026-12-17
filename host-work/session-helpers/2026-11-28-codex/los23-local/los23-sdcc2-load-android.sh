# System and vendor stay on read-only SD. Data is expanded into disposable RAM.
sd_open_card || abort_transfer 'SD card did not register'
sd_mount=/mnt/tb371fc-sd
partition="/sys/class/block/${card}p1"
read -r partition_number < "$partition/partition" || abort_transfer 'SD partition 1 missing'
[ "$partition_number" = 1 ] || abort_transfer 'unexpected SD partition number'
sd_make_readonly_node "$partition" /dev/tb371fc-sd-partition ||
    abort_transfer 'SD partition read-only guard failed'
"$bb" mkdir -p "$sd_mount" || abort_transfer 'SD mount point unavailable'
"$bb" mount -t vfat -o ro,nosuid,nodev,noexec /dev/tb371fc-sd-partition "$sd_mount" ||
    abort_transfer 'could not mount the first SD partition as FAT32'
sd_payload=$sd_mount/TB371FC-LOS23
"$bb" mount -t tmpfs -o size=4600m,mode=0700 tmpfs /tb371fc-images ||
    abort_transfer 'RAM data mount failed'
while read -r name _ digest; do
    case "$name" in
        system|vendor) image=$sd_payload/$name.raw ;;
        data)
            image=/tb371fc-images/data.raw
            sd_report 'decompressing data'
            if [ -n "${sd_data_observer:-}" ]; then
                "$sd_data_observer" "$image" &
                data_observer_pid=$!
            fi
            decompress_status=0
            (set -o pipefail; "$bb" gunzip -c "$sd_payload/data.gz" |
                /bin/tb371fc-sparse "$image") || decompress_status=$?
            if [ -n "${data_observer_pid:-}" ]; then
                kill "$data_observer_pid" 2>/dev/null || :
                wait "$data_observer_pid" 2>/dev/null || :
            fi
            [ "$decompress_status" = 0 ] ||
                abort_transfer "could not decompress SD data image (status $decompress_status)"
            ;;
        *) abort_transfer 'unexpected SD payload name' ;;
    esac
    sd_report "verifying $name"
    printf '%s  %s\n' "$digest" "$image" | "$bb" sha256sum -c - > /dev/kmsg 2>&1 ||
        abort_transfer "SD payload hash mismatch for $name"
    printf '<6>TB371FC_ANDROID_IMAGE_OK %s\n' "$name" > /dev/kmsg
done < /tb371fc-image-list
"$bb" losetup -r /dev/loop0 "$sd_payload/system.raw" || abort_transfer 'SD system loop failed'
"$bb" losetup -r /dev/loop1 "$sd_payload/vendor.raw" || abort_transfer 'SD vendor loop failed'
"$bb" losetup /dev/loop2 /tb371fc-images/data.raw || abort_transfer 'RAM data loop failed'
"$bb" umount -l /tb371fc-images || abort_transfer 'RAM data detach failed'
"$bb" umount -l "$sd_mount" || abort_transfer 'SD mount detach failed'
sd_report 'all three images verified, system/vendor SD loops read-only'
