#!/system/bin/sh
set -u
echo "=== PROPS ==="
getprop ro.product.device
getprop ro.product.board
getprop ro.twrp.version
getprop ro.boot.slot_suffix
getprop ro.boot.verifiedbootstate
getprop ro.boot.bootreason
cat /proc/cmdline
echo "=== PSTORE / RAMOOPS ==="
ls -la /sys/fs/pstore/ 2>&1
mount | grep -i pstore || true
grep -iE 'ramoops|pstore|dmesg|console|log' /proc/iomem 2>&1 | head -n 20
ls -la /sys/firmware/devicetree/base/reserved-memory/ 2>&1 | grep -iE 'ram|pstore|log|oops|dump' || true
echo "=== PON / SPMI / RESET ==="
dmesg | grep -iE 'pon|reason|reset|ramoops|pstore|warm|cold|reboot|bootreason|pmic|fault|panic|oops|shutdown' | head -n 40
for p in /sys/devices/platform/soc/*/*pon* /sys/bus/platform/devices/*pon* /sys/class/power_supply/battery; do
    if [ -d "$p" ]; then
        echo "--- $p ---"
        for f in "$p"/reason* "$p"/warm* "$p"/capacity "$p"/voltage_now "$p"/temp "$p"/status; do
            [ -r "$f" ] && echo "  $f=$(cat "$f" 2>/dev/null)"
        done
    fi
done
echo "=== /data/adb / cache / metadata / misc ==="
ls -la /tmp/recovery.log /cache/recovery/ 2>&1
echo "=== RAW VERIFY 3 PARTS ==="
echo "boot_a:"
dd if=/dev/block/by-name/boot_a bs=4096 count=$((31670272/4096)) 2>/dev/null | sha256sum
echo "vendor_a:"
dd if=/dev/block/mapper/vendor_a bs=4096 count=$((111751168/4096)) 2>/dev/null | sha256sum
echo "system_a:"
dd if=/dev/block/mapper/system_a bs=4096 count=$((1329352704/4096)) 2>/dev/null | sha256sum
echo "=== GPT RETRY CHECK ==="
readlink -f /dev/block/by-name/boot_a
blockdev --getsize64 /dev/block/sde
echo "=== DONE ==="
