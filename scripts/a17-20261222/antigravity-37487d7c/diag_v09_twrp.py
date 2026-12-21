import sys, time
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import rows, fastboot, tw_find, adb, sh, gpt, BPATH, VPATH, SPATH

print("ADB_ROWS:", rows())
print("FASTBOOT:", fastboot())
if not any(st == 'recovery' for _, st, _ in rows()):
    print("NOT_IN_RECOVERY_YET")
    sys.exit(1)
t = tw_find()
print("TWRP_TID:", t)
info = sh(t, r"""
echo "=== IDENT ==="
getprop ro.product.device; getprop ro.product.board; getprop ro.twrp.version; getprop ro.boot.slot_suffix
echo "=== BAT ==="
cat /sys/class/power_supply/battery/temp /sys/class/power_supply/battery/capacity /sys/class/power_supply/battery/voltage_now /sys/class/power_supply/battery/status 2>/dev/null || true
echo "=== PSTORE ==="
ls -la /sys/fs/pstore/ 2>/dev/null || true
for f in /sys/fs/pstore/*; do
  if [ -f "$f" ]; then
    echo "--- FILE: $f ($(wc -c < "$f") bytes) ---"
    tail -n 60 "$f"
  fi
done
echo "=== RESET REASON ==="
cat /proc/cmdline 2>/dev/null | tr ' ' '\n' | grep -iE 'bootreason|reset|slot|androidboot\.mode' || true
getprop ro.boot.bootreason 2>/dev/null || true
echo "=== MOUNTS ==="
grep -E ' /data | /vendor | /system | /tmp ' /proc/self/mountinfo 2>/dev/null || true
echo "=== CHECK HASHES ==="
dd if=/dev/block/by-name/boot_a bs=4096 count=$((31666176/4096)) 2>/dev/null | sha256sum
dd if=/dev/block/mapper/vendor_a bs=4096 count=$((111742976/4096)) 2>/dev/null | sha256sum
dd if=/dev/block/mapper/system_a bs=4096 count=$((1329352704/4096)) 2>/dev/null | sha256sum
""", 120)
print(info)
(SCR / "v09_twrp_diag.txt").write_text(info, encoding="utf-8")
gpt(t, False)
print("GPT_OK")
