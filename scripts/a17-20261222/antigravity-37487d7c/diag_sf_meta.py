import subprocess, sys, time
from pathlib import Path
SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, sh
from install7 import ADB

d = Pair(); t = d.u
p = subprocess.Popen(
    [ADB, '-t', str(t), 'shell', 'am instrument -w -e clip sceneA_only -e fmt 1010102 -e paceMs 350 -e loops 1 org.example.hdr10ptest/.Hdr10pInstr'],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
)
time.sleep(1.8)
out_sf = sh(t, "dumpsys SurfaceFlinger > /data/local/tmp/sf_dump.txt && grep -n -C 12 'SurfaceView\\[\\](BLAST)' /data/local/tmp/sf_dump.txt | head -n 90; echo '=== HDR META & DATASPACE ==='; grep -n -E 'hdr metadata|dataspace|BT2020|ST2084|desiredHdrSdr|maxLuminance|HDR10' /data/local/tmp/sf_dump.txt | head -n 60; rm -f /data/local/tmp/sf_dump.txt")
p.communicate(timeout=30)
print(out_sf)
