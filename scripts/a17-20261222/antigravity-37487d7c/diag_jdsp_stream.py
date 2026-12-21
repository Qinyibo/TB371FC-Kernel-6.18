import sys
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh

d = Pair()
t = d.u
print('TID=', t, 'WIFI=', d.w)
print('=== PS PROBE ===')
print(sh(t, "ps -A -o PID,NAME,ARGS | grep -i -E 'jdsp|app_process' || true"))
print('=== KILL ANY STALE PROBE ===')
print(root(t, "pkill -f '[J]dspStreamProbe' || true"))
print('=== LIVE STREAM + AUDIO_FLINGER ===')
print(sh(t, "CLASSPATH=/data/local/tmp/jdspstreamprobe.dex timeout 12 app_process /data/local/tmp JdspStreamProbe > /data/local/tmp/jdsp_s.out 2>&1 & P=$!; sleep 1.2; dumpsys media.audio_flinger | grep -i -A 16 -E 'Effect chain|James Audio|DynamicsProcessing|Effect ID|Tracks of' | head -n 90; echo '---WAIT---'; wait $P; echo RC=$?; cat /data/local/tmp/jdsp_s.out; rm -f /data/local/tmp/jdsp_s.out", 25))
print('=== LOGCAT ===')
print(sh(t, "logcat -d -t 150 | grep -i -E 'JamesDSP|AudioTrack|AudioEffect|AudioFlinger|JdspStream|DynamicsProcessing|AndroidRuntime|libc|DEBUG' | tail -n 50 || true"))
print('=== TOMBSTONES ===')
print(root(t, "ls -lt /data/tombstones | head -n 5"))
