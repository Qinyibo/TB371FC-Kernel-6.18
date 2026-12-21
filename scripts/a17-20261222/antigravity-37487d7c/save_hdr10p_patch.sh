#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p
TMP=$(mktemp -d /var/tmp/hdr10p_diff.XXXXXX)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/orig" "$TMP/new"
python3 - "$W" "$S" "$TMP" <<'PY'
import shutil, sys, subprocess
from pathlib import Path
W, S, T = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
src_script = (S / 'patch_sys_hdr10p.py').read_text(encoding='utf8')
ns = {}
# Extract FILES list safely
for line in src_script.splitlines():
    if 'BACKUP_DIR =' in line:
        break
files = [
    'frameworks/native/libs/tonemap/include/tonemap/tonemap.h',
    'frameworks/native/libs/tonemap/tonemap.cpp',
    'frameworks/native/libs/tonemap/tests/tonemap_test.cpp',
    'frameworks/native/libs/shaders/include/shaders/shaders.h',
    'frameworks/native/libs/shaders/shaders.cpp',
    'frameworks/native/libs/renderengine/include/renderengine/LayerSettings.h',
    'frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.h',
    'frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.cpp',
    'frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp',
    'frameworks/native/services/surfaceflinger/LayerFE.cpp',
    'frameworks/native/services/surfaceflinger/CompositionEngine/src/ClientCompositionRequestCache.cpp',
]
for rel in files:
    d1 = T / 'orig' / rel; d1.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(W / rel, d1)
    d2 = T / 'new' / rel; d2.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(W / rel, d2)
patched_py = src_script.replace("W = Path('/var/tmp/role47-01a293b9/ubuntu/work')", f"W = Path('{T}/new')").replace(
    "BACKUP_DIR = Path('/tmp/hdr10p_sys_orig_37487d7c')", f"BACKUP_DIR = Path('{T}/bak')"
)
pyf = T / 'apply_tmp.py'
pyf.write_text(patched_py, encoding='utf8')
subprocess.check_call(['python3', str(pyf), str(S / 'st2094_40_dev' / 'st2094_40.h')])
PY
diff -ruN "$TMP/orig" "$TMP/new" > "$OUT/st2094-40-system.patch" || true
ls -la "$OUT/st2094-40-system.patch"
wc -l "$OUT/st2094-40-system.patch"
