# Reset the USB transport between images while preserving the verified RAM files.
log "refreshing USB NCM before the last image"
kill "$relay_pid" || abort_transfer 'could not stop the NCM log relay'
wait "$relay_pid" 2>/dev/null || :
"$bb" rm -f /dev/tb371fc-relay-ready || abort_transfer 'could not clear the relay marker'
printf '\n' > "$gadget/UDC" || abort_transfer 'USB NCM gadget did not unbind'
"$bb" sleep 2
write_attribute "$gadget/UDC" "${udc##*/}"
remaining=45
while [ "$remaining" -gt 0 ]; do
    if read -r state < "$udc/state" && [ "$state" = configured ] && create_serial_node; then
        break
    fi
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
[ "$remaining" -gt 0 ] || abort_transfer 'USB NCM gadget did not re-enumerate'
"$bb" stty -F /dev/ttyGS0 raw -echo -ixon -ixoff || abort_transfer 'NCM raw mode failed'
/bin/tb371fc-android-guard relay &
relay_pid=$!
remaining=10
while [ ! -e /dev/tb371fc-relay-ready ] && [ "$remaining" -gt 0 ]; do
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
[ -e /dev/tb371fc-relay-ready ] || abort_transfer 'NCM log relay did not restart'
"$bb" ip -4 addr show dev "$ncm_iface" | "$bb" grep -q '192.168.237.2/30' ||
    abort_transfer 'USB NCM address lost after rebinding'
printf '<6>TB371FC_NATIVE_NCM_REBOUND\n' > /dev/kmsg
