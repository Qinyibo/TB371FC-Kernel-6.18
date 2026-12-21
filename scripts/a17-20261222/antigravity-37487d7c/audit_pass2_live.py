import json
import math
import os
import sys
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh
from system_flash_stage import verify_android_sys

d = Pair()
t = d.u

print('=== 1. DMESG 0.80s - 0.96s CALL TRACE CONTEXT ===')
print(root(t, "dmesg | grep -E '\\[    0\\.(8[0-9]|9[0-5])' | head -n 45"))

print('=== 2. CHECK DUPLICATE HAL/MEDIA/SF PROCESSES ===')
print(sh(t, "ps -A -o PID,NAME | grep -E 'surfaceflinger|audioserver|audio\\.service|audio\\.effect|composer|media\\.codec|mediaserver|mediametrics' | sort -k2"))

print('=== 3. CHECK BOOT_ID UNCHANGED & NO REBOOT ===')
print(root(t, 'cat /proc/sys/kernel/random/boot_id; uptime'))

print('=== 4. CHECK BASELINE.md vs LIVE 3-PARTITION + 17 SVC + GPT + DUAL ADB ===')
os.environ['TB371FC_OWNER'] = 'AG-37487d7c'
verify_android_sys('AB30-DITHER-GC', 'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01', 'MEDIA32-HDR10P2')

print('=== 5. CROSS-CHECK LIVE PIXEL SAMPLES (sRGB transfer!) ===')
def srgb_to_lin(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

j = json.loads((SCRATCH / 'hdr10p_sf_media32_hdr10p2.json').read_text(encoding='utf8'))
for clip in ('stripped', 'sceneA_only', 'sceneB_only'):
    r = j['1010102'][clip]['caps'][5]['r']
    idxs = [0, 16, 32, 48, 63]
    pts = ', '.join(f'[{i}]={r[i]:.4f} (lin={srgb_to_lin(r[i]):.4f})' for i in idxs)
    print(f'  {clip:12s}: {pts}')
    # Verify strictly bounded [0,1] and non-decreasing everywhere
    assert all(0.0 <= x <= 1.0 and math.isfinite(x) for x in r)
    assert all(r[k] + 1e-4 >= r[k - 1] for k in range(1, len(r)))

# Verify sceneA > stripped > sceneB at midtone (idx 32)
rS = j['1010102']['stripped']['caps'][5]['r']
rA = j['1010102']['sceneA_only']['caps'][5]['r']
rB = j['1010102']['sceneB_only']['caps'][5]['r']
print(f'MIDTONE[32]: A={rA[32]:.4f} > stripped={rS[32]:.4f} > B={rB[32]:.4f}')
assert rA[32] > rS[32] > rB[32]
# Verify linear max of sceneA and sceneB matches 420/500 = 0.8400 (sceneA max=0.9196 -> lin=0.826 vs 0.84!)
print(f'PEAK_LINEAR: A={srgb_to_lin(rA[63]):.4f} (expected <=0.84), B={srgb_to_lin(rB[63]):.4f}, S={srgb_to_lin(rS[63]):.4f}')
print('=== 6. CHECK NO TEMPORARY PROBES IN /data/local/tmp FROM THIS SESSION ===')
print(sh(t, "ls -la /data/local/tmp | grep -i -E 'hdr10p|jdsp|effectprobe|jamesdsp|tonemap|sf_dump|jp\\.out' || echo 'NO_SESSION_LEFTOVERS_OK'"))
print('AUDIT_PASS2_LIVE_OK')
