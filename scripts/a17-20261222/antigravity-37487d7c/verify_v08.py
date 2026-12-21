import sys
from pathlib import Path

sys.path.insert(0, r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
from boot_flash import Pair, root, sh, adb

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
d = Pair()
t = d.u
out = []
out.append('=== APEX & LIBJAMESDSPAIDL ===')
out.append(root(t, 'ls -laZ /apex/com.android.hardware.audio/lib64/soundfx/libjamesdspaidl.so; mount | grep audio || true'))
out.append('=== AUDIO PROCS & SPAT PROP ===')
out.append(sh(t, "ps -A -o PID,NAME | grep -E 'audioserver|audio\\.effect|audio\\.service|media\\.codec|surfaceflinger' || true"))
out.append('prop_spat=[' + sh(t, 'getprop ro.audio.spatializer_enabled') + ']')
out.append('=== PUSH & RUN EFFECTPROBE + JAMESDSPPROBE ===')
adb('-t', t, 'push', str(SCRATCH / 'effectprobe.dex'), '/data/local/tmp/effectprobe.dex', timeout=20)
adb('-t', t, 'push', str(SCRATCH / 'jamesdspprobe.dex'), '/data/local/tmp/jamesdspprobe.dex', timeout=20)
out.append(sh(t, 'CLASSPATH=/data/local/tmp/effectprobe.dex app_process /data/local/tmp EffectProbe 2>&1', 30))
out.append('--- JAMESDSP PROBE ---')
out.append(sh(t, 'CLASSPATH=/data/local/tmp/jamesdspprobe.dex app_process /data/local/tmp JamesDspProbe 2>&1', 30))
out.append('=== IFactory queryProcessing(null) ===')
out.append(root(t, 'service call android.hardware.audio.effect.IFactory/default 2 i32 0 2>&1 | head -n 60'))
out.append('=== DUMPSYS AUDIO SPATIALIZER ===')
out.append(sh(t, "dumpsys audio | grep -E 'mHasSpatializerEffect|isSpatializerEnabled' || true"))
out.append('=== HEVC HDR10+ CHECK ===')
out.append(sh(t, "dumpsys media.player | grep -E 'c2\\.v4l2\\.hevc\\.decoder|Main10HDR10Plus' || true"))
out.append('=== TOMBSTONES & LOGCAT JDSP ===')
out.append(root(t, 'ls -lt /data/tombstones 2>/dev/null | head -n 6 || true'))
out.append(sh(t, "logcat -d | grep -i -E 'jamesdsp|libjamesdsp|AudioEffect|audio_effects' | tail -n 30 || true"))
out.append('=== CLEANUP PROBES ===')
out.append(sh(t, 'rm -f /data/local/tmp/effectprobe.dex /data/local/tmp/jamesdspprobe.dex && echo CLEANED'))
text = '\n'.join(out)
p = SCRATCH / 'v08_live_verify.txt'
p.write_text(text, encoding='utf8')
print('WROTE', p, len(text))
