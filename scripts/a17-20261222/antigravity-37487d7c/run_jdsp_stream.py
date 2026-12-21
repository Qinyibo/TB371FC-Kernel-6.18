import subprocess
import sys
import time
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh, adb
from install7 import ADB

d = Pair()
t = d.u
adb('-t', t, 'push', str(SCRATCH / 'jdspstreamprobe.dex'), '/data/local/tmp/jdspstreamprobe.dex', timeout=20)
p = subprocess.Popen(
    [ADB, '-t', str(t), 'shell', 'CLASSPATH=/data/local/tmp/jdspstreamprobe.dex app_process /data/local/tmp JdspStreamProbe'],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
)
time.sleep(1.1)
af = sh(t, "dumpsys media.audio_flinger | grep -i -A 18 -E 'Effect chain|James Audio|DynamicsProcessing|Effect ID' || true")
out, err = p.communicate(timeout=25)
print('=== PROBE ===\n' + out + err)
print('=== AUDIOFLINGER LIVE CHAINS ===\n' + af)
print('=== TOMBSTONES ===\n' + root(t, 'ls -lt /data/tombstones | head -n 4'))
print('=== LOGCAT JDSP/DP ===\n' + sh(t, "logcat -d | grep -i -E 'JamesDSP|DynamicsProcessing|AudioPolicyEffects|AudioFlinger.*effect' | tail -n 25 || true"))
sh(t, 'rm -f /data/local/tmp/jdspstreamprobe.dex')
