#!/usr/bin/env bash
set -euo pipefail
workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
inputs=$workspace/work/los23-inputs
project=$workspace/work/TB371FC-android-continue
base=/var/tmp/tb371fc-los23-local-20261128
run=$base/transport
archive=$inputs/LineageOS-23.0-20260109-VANILLA-EXT4-GSI.7z
vendor=$inputs/vendor-b-final-erofs.img
mkdir "$run"
cd "$run"
printf '%s  %s\n' 9005c9178e914ac0f6f957c83d38121abf5988be59730c7c9beb3baeb3cfaaaa "$archive" \
    fc52e85c6259cc0e634a6f481a07e48daf459ca0abc9ca4ebfe913c60a57303f "$vendor" | sha256sum -c -
"$base/tools/usr/lib/7zip/7z" x -y "$archive" -oextracted
shopt -s nullglob
system=(extracted/*.img)
(( ${#system[@]} == 1 ))
mv -- "${system[0]}" system.raw
file system.raw
printf '%s\n' '/dev/block/loop2 /data ext4 noatime,nosuid,nodev latemount,wait' > fstab.data
cat > init.native.rc <<'RC'
on late-fs
    mount_all /fstab.tb371fc --late

on property:sys.boot_completed=1
    write /dev/kmsg "TB371FC_NATIVE_SYS_BOOT_COMPLETED=1"
RC
cp -- "$project/scripts/los23/qemu/vndk-qemu.rc" vndk.rc
sed -i 's/\r$//' vndk.rc
cat > edit-system.debugfs <<'DEBUGFS'
write fstab.data /fstab.tb371fc
ea_set /fstab.tb371fc security.selinux u:object_r:rootfs:s0
write init.native.rc /system/etc/init/init.tb371fc-native.rc
ea_set /system/etc/init/init.tb371fc-native.rc security.selinux u:object_r:system_file:s0
rm /system/etc/init/vndk.rc
write vndk.rc /system/etc/init/vndk.rc
ea_set /system/etc/init/vndk.rc security.selinux u:object_r:system_file:s0
DEBUGFS
debugfs -w -f edit-system.debugfs system.raw > edit-system.log 2>&1
debugfs -R 'dump /fstab.tb371fc fstab.readback' system.raw
debugfs -R 'dump /system/etc/init/init.tb371fc-native.rc init.readback' system.raw
debugfs -R 'dump /system/etc/init/vndk.rc vndk.readback' system.raw
cmp fstab.data fstab.readback
cmp init.native.rc init.readback
cmp vndk.rc vndk.readback
cp -- "$vendor" vendor.raw
truncate -s 2G data.raw
mkfs.ext4 -F -q -m 0 -L TB371FC_DATA data.raw
sha256sum system.raw vendor.raw data.raw > images.sha256
for name in system vendor data; do
    gzip -n -1 -c "$name.raw" > "$name.gz"
done
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256 transport.sha256 transport.sizes
