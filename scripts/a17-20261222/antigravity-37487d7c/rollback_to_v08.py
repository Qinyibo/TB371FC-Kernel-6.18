import sys, time
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import (
    TARGETS as BOOTS, VPATH, log, check, sh, local, gpt, adb, root,
)
from install7 import tw_find, prepare_vendor, reconnect, rows
from vendor_flash_stage import VENDORS
from system_flash_stage import verify_parts_sys
from v09_flash import verify_android_v, tw_state_v

old_v = 'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144'
new_v = 'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01'
boot_label = 'AB30-DITHER-GC'
sys_label = 'MEDIA32-HDR10P2'

local(BOOTS[boot_label][:3])
local(VENDORS[new_v][:3])
t = tw_find()
tw_state_v(t, boot_label, old_v, sys_label)
dst = prepare_vendor(t, VENDORS[new_v][:3])
check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == VENDORS[new_v][2], 'staged mismatch')
log('rolling back vendor_a V09 -> V08', VENDORS[new_v][1], VENDORS[new_v][2])
out = sh(t, 'set -e; dd if=' + dst + ' of=' + VPATH + ' bs=1048576 conv=fsync; blockdev --flushbufs ' + VPATH + '; echo SYNC_DONE', 90)
check('SYNC_DONE' in out, 'sync incomplete')
verify_parts_sys(t, boot_label, new_v, sys_label, False)
gpt(t, False)
log('TWRP rollback readback passed; rebooting to Android')
adb('-t', t, 'reboot', timeout=15)

# Wait up to 90s for Android USB (and TLS)
start = time.monotonic()
found = None
while time.monotonic() - start < 95:
    rs = rows()
    dev = [tid for _, st, tid in rs if st == 'device']
    if dev:
        booted = [tid for tid in dev if sh(tid, 'getprop sys.boot_completed 2>/dev/null || true').strip() == '1']
        if booted:
            found = booted[0]
            log('ANDROID BOOTED tid=', found, 'rows=', rs)
            break
    time.sleep(1.5)
check(found is not None, f'Android did not boot within 95s: rows={rows()}')
pstore = root(found, r"""
echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
echo "BOOTREASON=$(getprop ro.boot.bootreason)"
echo "PSTORE_LS=$(ls -la /sys/fs/pstore/ 2>&1)"
for f in /sys/fs/pstore/*; do
  if [ -f "$f" ]; then
    echo "--- $f ---"
    tail -n 40 "$f"
  fi
done
""")
print(pstore)
(SCR / "v08_rollback_pstore.txt").write_text(pstore, encoding="utf-8")
# Full Android check if TLS is up too
try:
    verify_android_v(boot_label, new_v, sys_label)
except Exception as e:
    log('NOTE verify_android_v:', e)
