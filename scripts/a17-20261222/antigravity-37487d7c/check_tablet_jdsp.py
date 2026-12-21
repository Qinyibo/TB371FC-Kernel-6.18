import sys
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, sh

d = Pair()
t = d.u
print('build.type=', sh(t, 'getprop ro.build.type'))
print('which su=', sh(t, 'which su || true'))
print('su paths=', sh(t, 'ls -la /system/bin/su /system/xbin/su /debug_ramdisk/su 2>&1 || true'))
print('installed dsp pkgs=', sh(t, "pm list packages | grep -i -E 'james|dsp|lightning' || true"))
print('vol music=', sh(t, 'cmd media_session volume --stream 3 --get 2>&1 || true'))
print('display interactive=', sh(t, "dumpsys power | grep -E 'mWakefulness=|Display Power:' | head -n 5"))
