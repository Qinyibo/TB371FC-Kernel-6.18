#!/system/bin/sh
set -u
echo "=== SLOT / PROP / PSTORE ==="
bootctl get-current-slot
bootctl is-slot-marked-successful 0
getprop sys.boot_completed
getprop ro.build.id
uname -r
ls -la /sys/fs/pstore/ 2>&1
cat /sys/module/tb371fc_smb1396_pps/parameters/enable
cat /sys/class/power_supply/mm8013/capacity /sys/class/power_supply/mm8013/voltage_now /sys/class/power_supply/mm8013/temp
echo "=== WIFI / ADB TLS ==="
dumpsys adb | grep -E "tls_port|connected|wifi" | head -n 6
ip -4 addr show wlan0 | grep inet
iw phy phy0 wowlan show | tr '\n' ' '; echo
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== AUDIO EFFECTS CONFIG + JAMESDSP ==="
sha256sum /vendor/etc/audio_effects_config.xml
grep -n -C 3 "deviceEffects\|AUDIO_DEVICE_OUT_SPEAKER\|jamesdsp\|postprocess" /vendor/etc/audio_effects_config.xml
echo "=== AUDIO_FLINGER DEVICE EFFECTS / JAMESDSP ==="
dumpsys media.audio_flinger | grep -i -C 6 -E "Device Effects|James Audio DSP|jamesdsp|Effect Chain|f27317f4|f98765f4" | head -n 55
echo "=== AUDIO_FLINGER FULL EFFECTS SUMMARY ==="
dumpsys media.audio_flinger | grep -E "Output thread|Standby:|Sample rate:|Process time ms|Effects count|underrun|Device:" | head -n 30
echo "=== LOGCAT JAMESDSP / EFFECT / APEX / AUDIO ==="
logcat -d -b main,system | grep -iE "jamesdsp|DeviceEffect|AudioPolicyEffects|AudioFlinger.*effect|effect.*fail|apexd.*audio" | tail -n 30
echo "=== TOMBSTONES ==="
ls -lt /data/tombstones/ 2>&1 | head -n 8
echo "=== VERIFY VENDOR/BOOT/SYSTEM HASHES ==="
dd if=/dev/block/by-name/boot_a bs=4096 count=$((31670272/4096)) 2>/dev/null | sha256sum
dd if=/dev/block/mapper/vendor_a bs=4096 count=$((111751168/4096)) 2>/dev/null | sha256sum
dd if=/dev/block/mapper/system_a bs=4096 count=$((1329352704/4096)) 2>/dev/null | sha256sum
echo "=== HWC04 / HDR ==="
dumpsys SurfaceFlinger | grep -m 1 "HWC Support:"
dumpsys display | grep -m 1 "hdrCapabilities "
echo "=== CHECK THREADS FOR convBench ==="
ps -AT | grep -iE "audio|james|conv|bench" | head -n 25
echo "=== SERVICES COUNT ==="
service list | wc -l
