import sys
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import rows, root, sh

rs = rows()
print("ADB_ROWS:", rs)
t = [tid for _, st, tid in rs if st == 'device'][0]
print("USING:", t)
out = root(t, r"""
echo "=== 1. HEALTH & DUAL ADB ==="
echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
echo "WAKE=$(dumpsys power | grep -m1 mWakefulness=)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>&1 | tail -n 1 || true)"
echo "TLS=$(settings get global adb_wifi_enabled)"
echo "=== 2. TOMBSTONES ==="
ls -la --full-time /data/tombstones/ 2>&1 | head -n 20
echo "=== 3. DROPBOX (SYSTEM_SERVER / CRASH / BOOT / WATCHDOG) ==="
ls -la --full-time /data/system/dropbox/ 2>&1 | tail -n 30
echo "=== 4. ANR & MISC RECOVERY ==="
ls -la --full-time /data/anr/ /data/misc/recovery/ 2>&1 | head -n 20
echo "=== 5. RESOURCE CACHE ==="
ls -la --full-time /data/resource-cache/ 2>&1 | grep -iE 'TB371FC|Framework' || true
echo "=== 6. CHECK LAST DROPBOX CRASH IF ANY FROM TODAY ==="
for f in $(ls -t /data/system/dropbox/* 2>/dev/null | head -n 8); do
  echo "--- DROPBOX: $f ---"
  case "$f" in
    *.gz) zcat "$f" 2>/dev/null | head -n 25 || true ;;
    *) head -n 25 "$f" 2>/dev/null || true ;;
  esac
done
echo "=== 7. CHECK LOGCAT RECOVERY/RESCUE/IDMAP ==="
logcat -d -b all | grep -iE 'TB371FCFramework|idmap|RescueParty|apexd.*fail|system_server.*crash' | tail -n 20 || true
echo "=== 8. CHECK DISPLAY SETTINGS & CURRENT REFRESH RATE ==="
dumpsys display | grep -E 'mDefaultRefreshRate:|mDefaultPeakRefreshRate:|renderRate=' | head -n 6
""")
print(out)
(SCR / "v08_after_v09_blackscreen.txt").write_text(out, encoding="utf-8")
