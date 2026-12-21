import json
import shutil
import sys
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh, ROOT, gpt, power
from system_flash_stage import verify_android_sys

# 1. Exact row-by-row parity check for stripped between stock MEDIA32 and MEDIA32-HDR10P2
base_j = json.loads((SCRATCH / 'hdr10p_sf_baseline_media32.json').read_text(encoding='utf8'))
new_j = json.loads((SCRATCH / 'hdr10p_sf_media32_hdr10p2.json').read_text(encoding='utf8'))
for fmt in ('1010102', '8888'):
    br = base_j[fmt]['stripped']['caps'][5]['r']
    nr = new_j[fmt]['stripped']['caps'][5]['r']
    maxd = max(abs(a - b) for a, b in zip(br, nr))
    print(f'STRIPPED_PARITY fmt={fmt} max_row_diff={maxd:.6f}')
    assert maxd == 0.0, f'stripped mismatch {fmt}: {maxd}'
    # Also verify dynamic frames 0..3 == sceneA, 4..7 == sceneB, 8..11 == stripped
    for fi in range(12):
        want = 'sceneA_only' if fi < 4 else ('sceneB_only' if fi < 8 else 'stripped')
        dr = new_j[fmt]['dynamic']['caps'][fi]['r']
        wr = new_j[fmt][want]['caps'][fi]['r']
        md = max(abs(a - b) for a, b in zip(dr, wr))
        assert md == 0.0, f'dynamic frame {fi} != {want}: {md}'
    print(f'DYNAMIC_EXACT_SWITCH fmt={fmt} 0..3==A 4..7==B 8..11==stripped PASS')

# Archive evidence
ev_dir = ROOT / 'sys-hdr10p'
for fn in ['hdr10p_sf_baseline_media32.json', 'hdr10p_sf_media32_hdr10p.json', 'hdr10p_sf_media32_hdr10p2.json']:
    shutil.copy2(SCRATCH / fn, ev_dir / fn)
print('EVIDENCE_ARCHIVED_TO', ev_dir)

# 2. Cleanup test APK & temp files + live sanity checks
d = Pair()
t = d.u
print('UNINSTALL_TEST_APK:', sh(t, 'pm uninstall org.example.hdr10ptest || true'))
print('TMP_CLEAN:', sh(t, 'rm -f /data/local/tmp/hdr10p* /data/local/tmp/jdsp* /data/local/tmp/sf_dump.txt /data/local/tmp/libtonemap_test && ls -la /data/local/tmp'))
print('=== HEVC HDR10+ STILL ADVERTISED ===')
print(sh(t, "dumpsys media.player | grep -E 'c2\\.v4l2\\.hevc\\.decoder|Main10HDR10Plus' || true"))
print('=== JDSP SO STILL LIVE ===')
print(root(t, 'ls -laZ /apex/com.android.hardware.audio/lib64/soundfx/libjamesdspaidl.so'))
print('=== AUDIO SPATIALIZER HONEST ===')
print(sh(t, "dumpsys audio | grep -E 'mHasSpatializerEffect|isSpatializerEnabled' || true"))
print('=== SF/SKSL ERRORS CHECK ===')
print(sh(t, "logcat -d | grep -i -E 'LinearColorFilter|construction error|SIGABRT|SIGSEGV|FATAL EXCEPTION' | tail -n 20 || true"))
print('=== TOMBSTONES ===')
print(root(t, 'ls -lt /data/tombstones | head -n 5'))
print('=== SCREEN & VOLUME ===')
print(sh(t, "dumpsys power | grep -E 'mWakefulness=' | head -n 2"))
print(sh(t, 'cmd media_session volume --stream 3 --get 2>&1 || true'))
print('=== FULL 3-PART + 17-SVC + GPT + DUAL ADB ===')
import os
os.environ['TB371FC_OWNER'] = 'AG-37487d7c'
verify_android_sys('AB30-DITHER-GC', 'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01', 'MEDIA32-HDR10P2')
print('FINAL_CLOSEOUT_PASS')
