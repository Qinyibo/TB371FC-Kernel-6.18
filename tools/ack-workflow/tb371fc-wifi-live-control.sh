#!/system/bin/sh
# Reapply the 159 platform Wi-Fi control in this disposable Android boot.
set -eu
test "$#" -eq 1
test "$(cat /proc/sys/kernel/random/boot_id)" = "$1"
test "$(id -u)" = 0
test "$(getprop ro.adb.secure)" = 1
test "$(getprop ro.boot.hardware)" = tb371fc
test "$(readlink /proc/self/ns/mnt)" = "$(readlink /proc/1/ns/mnt)"
test "$(cat /sys/bus/pci/devices/0000:01:00.0/device)" = 0x1101
grep ' / /data ' /proc/self/mountinfo | grep -F ' - ext4 /dev/block/loop2 ' >/dev/null
grep -q '^name.*: michael_mic$' /proc/crypto
test "$(getprop init.svc.hwservicemanager)" = running

manifest=/vendor/etc/vintf/manifest/android.hardware.wifi@1.0-service.xml
test "$(sha256sum "$manifest" | cut -d ' ' -f 1)" = 5b785b5e6f63baab071ca757ec3e5bf0ee7a877186c17e2b36ce5bc63112756e
work=/data/local/tmp/tb371fc-wifi-control
mkdir -m 700 "$work"
cp -- "$manifest" "$work/original.xml"
printf '<manifest version="1.0" type="device"/>\n' > "$work/platform.xml"
chmod 0644 "$work/platform.xml"
chcon u:object_r:vendor_configs_file:s0 "$work/platform.xml"

for path in /data/vendor/wifi/wpa /data/vendor/wifi/wpa/sockets; do
    test ! -L "$path"
    mkdir -p "$path"
    chown 1010:1010 "$path"
    chmod 0770 "$path"
    restorecon "$path"
done

printf '<4>TB371FC_NATIVE_IO Wi-Fi runtime control starting\n' > /dev/kmsg
cat /proc/uptime
mount -o bind "$work/platform.xml" "$manifest"
cmp "$work/platform.xml" "$manifest"
setprop ctl.stop vendor.wifi_hal_legacy
setprop ctl.restart hwservicemanager
