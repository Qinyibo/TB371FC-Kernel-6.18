# Expose a disposable /misc only during this debug boot.
misc_abort()
{
    printf 'TB371FC_NATIVE_SD volatile misc failed: %s\n' "$*" > /dev/ttyGS0
    "$bb" sleep 1
    abort_transfer "$*"
}
IFS=: read -r misc_major misc_minor < /sys/class/block/loop3/dev ||
    misc_abort 'missing loop3 device number'
[ "$misc_major" = 7 ] || misc_abort 'loop3 is not in the loop major'
"$bb" mknod -m 0600 /dev/loop3 b "$misc_major" "$misc_minor" ||
    misc_abort 'could not create loop3 node'
# Stage 2 has a minimal /dev. Create a zero source for this one operation.
"$bb" mknod -m 0600 /dev/tb371fc-zero c 1 5 ||
    misc_abort 'could not create a private zero device'
misc_image=/tb371fc-images/misc.raw
"$bb" dd if=/dev/tb371fc-zero of="$misc_image" bs=65536 count=1 2>/dev/kmsg ||
    misc_abort 'RAM misc image allocation failed'
"$bb" rm /dev/tb371fc-zero
"$bb" losetup /dev/loop3 "$misc_image" 2>/dev/kmsg ||
    misc_abort 'RAM misc attachment failed'
read -r misc_backing < /sys/class/block/loop3/loop/backing_file ||
    misc_abort 'could not verify RAM misc backing file'
[ "$misc_backing" = "$misc_image" ] || misc_abort "unexpected loop3 backing: $misc_backing"
sd_report 'Boot Control /misc is loop3 backed by disposable RAM'
