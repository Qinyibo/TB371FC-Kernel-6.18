import sys
from pathlib import Path
sys.path.insert(0, r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
from boot_flash import Pair, root, sh

d = Pair(); t = d.u
out = []
out.append('=== /vendor/etc/audio* ===')
out.append(root(t, 'ls -laZ /vendor/etc/audio* /vendor/etc/*effect* 2>&1 || true'))
out.append('=== /system/etc/audio* ===')
out.append(root(t, 'ls -la /system/etc/audio* /system/etc/*effect* 2>&1 || true'))
out.append('=== audioserver / audio_policy / effectconfig logcat (early) ===')
out.append(root(t, "logcat -b all -d | grep -i -E 'effect|spatial|deviceEffects|audio_effects|dynamics|libeffectconfig|AudioFlinger|AudioPolicy' | head -n 120 || true"))
out.append('=== audio_policy_configuration.xml ===')
out.append(root(t, 'cat /vendor/etc/audio_policy_configuration.xml 2>&1 || true'))
out.append('=== audio_module_config_primary.xml ===')
out.append(root(t, 'ls -la /vendor/etc/audio/ /vendor/etc/audio_* 2>&1 || true'))
out.append('=== SurfaceFlinger HDR & ColorMode ===')
out.append(root(t, "dumpsys SurfaceFlinger | grep -i -A 25 -E 'Display .*color modes|HDR|Dataspace|colorMode' | head -n 80 || true"))
p = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch\v07_diag.txt')
p.write_text('\n'.join(out), encoding='utf8')
print('WROTE', p, p.stat().st_size)
