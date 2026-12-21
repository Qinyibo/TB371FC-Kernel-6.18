import subprocess
import sys
import time
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, sh, root
from install7 import ADB

d = Pair()
t = d.u
sh(t, 'logcat -c')
p = subprocess.Popen(
    [ADB, '-t', str(t), 'shell', 'am instrument -w -e clip sceneA_only -e fmt 1010102 -e paceMs 350 -e loops 1 org.example.hdr10ptest/.Hdr10pInstr'],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
)
time.sleep(1.8)
sf = sh(t, "dumpsys SurfaceFlinger | grep -i -A 8 -E 'Hdr10pSfTest|SurfaceView|hdr|VirtualDisplay|ColorMode|LinearEffect|RenderEngine|maxLum|display' | head -n 140")
lc = sh(t, "logcat -d | grep -i -E 'CCodec|hdr10|2094|RenderEngine|LinearColor|SurfaceFlinger|Tonemap|Hdr10pSf' | head -n 60")
out, err = p.communicate(timeout=30)
print('=== INST ===\n' + out + err)
print('=== DUMPSYS SF ===\n' + sf)
print('=== LOGCAT ===\n' + lc)
print('=== FMT_CHANGED & IMAGE_FMT ===')
print(sh(t, "logcat -d -s Hdr10pSf:I | grep -E 'VD_CREATED|SURFACE_READY|IMAGE_FMT|FMT_CHANGED|OUT frame=0|DONE'"))
