# Export only the SDCC2 card previously identified by the read-only probe.
sd_open_card || abort_transfer 'SD export: card did not register'
read -r expected_sectors expected_sha256 < /tb371fc-sd-export-identity ||
    abort_transfer 'SD export: missing card identity'
read -r actual_sectors < "/sys/class/block/$card/size" ||
    abort_transfer 'SD export: card size unavailable'
[ "$expected_sectors" = "$actual_sectors" ] ||
    abort_transfer 'SD export: card size changed'
actual_sha256=$(
    set -o pipefail
    "$bb" dd if=/dev/tb371fc-sd bs=65536 count=16 2>/dev/null | "$bb" sha256sum
) || abort_transfer 'SD export: card fingerprint read failed'
[ "${actual_sha256%% *}" = "$expected_sha256" ] ||
    abort_transfer 'SD export: card fingerprint changed'

kill "$relay_pid" || abort_transfer 'SD export: CDC relay cannot be restarted'
wait "$relay_pid" 2>/dev/null || :
"$bb" rm -f /dev/tb371fc-relay-ready
printf '\n' > "$gadget/UDC" || abort_transfer 'SD export: USB unbind failed'
storage=$gadget/functions/mass_storage.sd
lun=$storage/lun.0
"$bb" mkdir "$storage" || abort_transfer 'SD export: mass storage unavailable'
write_attribute "$gadget/idProduct" 0x0107
write_attribute "$gadget/bDeviceClass" 0xef
write_attribute "$gadget/bDeviceSubClass" 2
write_attribute "$gadget/bDeviceProtocol" 1
write_attribute "$gadget/strings/0x409/serialnumber" TB371FC-SD-PREP
write_attribute "$lun/removable" 1
write_attribute "$lun/nofua" 0
write_attribute "$lun/inquiry_string" TB371FC-SD-PREP
"$bb" blockdev --setrw /dev/tb371fc-sd || abort_transfer 'SD export: card is write-protected'
write_attribute "$lun/file" /dev/tb371fc-sd
"$bb" ln -s "$storage" "$config/mass_storage.sd" || abort_transfer 'SD export: link failed'
write_attribute "$gadget/UDC" "${udc##*/}"

attempt=30
while [ "$attempt" -gt 0 ]; do
    if read -r state < "$udc/state" && [ "$state" = configured ] && create_serial_node; then break; fi
    "$bb" sleep 1
    attempt=$((attempt - 1))
done
[ "$attempt" -gt 0 ] || abort_transfer 'SD export: USB rebind timed out'
"$bb" stty -F /dev/ttyGS0 raw -echo -ixon -ixoff || abort_transfer 'SD export: CDC raw mode failed'
printf 'TB371FC_NATIVE_SD_EXPORT_READY sectors=%s\n' "$actual_sectors" > /dev/ttyGS0
while IFS= read -r request < /dev/ttyGS0; do
    [ "$request" = TB371FC-SD-FINISH ] || continue
    # Host has dismounted the FAT32 volume before sending this marker.
    "$bb" sync
    printf 'TB371FC_NATIVE_SD_EXPORT_FINISHED\n' > /dev/ttyGS0
    "$bb" sleep 1
    printf '\n' > "$gadget/UDC"
    printf '\n' > "$lun/file"
    "$bb" blockdev --setro /dev/tb371fc-sd || stop 'SD export: could not restore card read-only'
    /bin/tb371fc-reboot
    stop 'SD export returned from reboot helper'
done
stop 'SD export CDC control closed'
