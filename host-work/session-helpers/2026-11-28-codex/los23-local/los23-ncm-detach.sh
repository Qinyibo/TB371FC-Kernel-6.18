# Sourced into the diagnostic init after all three RAM images are verified.
log 'finished NCM transfer, switching to CDC ACM'
kill "$relay_pid" || abort_transfer 'could not stop the NCM-era log relay'
wait "$relay_pid" 2>/dev/null || :
"$bb" rm -f /dev/tb371fc-relay-ready || abort_transfer 'could not clear the relay marker'

printf '\n' > "$gadget/UDC" || abort_transfer 'USB gadget did not unbind'
"$bb" rm "$config/ncm.usb0" || abort_transfer 'could not unlink NCM'
"$bb" rmdir "$ncm_function" || abort_transfer 'could not remove NCM'
write_attribute "$gadget/idProduct" 0x0104
write_attribute "$gadget/bDeviceClass" 0x02
write_attribute "$gadget/bDeviceSubClass" 0x02
write_attribute "$gadget/bDeviceProtocol" 0
write_attribute "$gadget/UDC" "${udc##*/}"

remaining=30
while [ "$remaining" -gt 0 ]; do
    if read -r state < "$udc/state" && [ "$state" = configured ] && create_serial_node; then
        break
    fi
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
[ "$remaining" -gt 0 ] || abort_transfer 'CDC-only gadget did not re-enumerate'
"$bb" stty -F /dev/ttyGS0 raw -echo -ixon -ixoff || abort_transfer 'CDC-only raw mode failed'
/bin/tb371fc-android-guard relay &
remaining=10
while [ ! -e /dev/tb371fc-relay-ready ] && [ "$remaining" -gt 0 ]; do
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
[ -e /dev/tb371fc-relay-ready ] || abort_transfer 'CDC-only log relay did not start'
printf '<6>TB371FC_NATIVE_NCM_OFF CDC ACM re-enumerated\n' > /dev/kmsg
