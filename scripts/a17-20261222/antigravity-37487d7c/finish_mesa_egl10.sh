#!/bin/sh
set -eu
MESA=/var/tmp/gpu17-1221-fc-r5/mesa-qpr2
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa
# Restore original CRLF cleanly, then apply minimal 4-line patch preserving exact line endings!
cp /var/tmp/platform_android.c.orig "$MESA/src/egl/drivers/dri2/platform_android.c"
python3 - "$MESA/src/egl/drivers/dri2/platform_android.c" <<'PY'
import sys
p = sys.argv[1]
raw = open(p, 'rb').read()
crlf = b'\r\n' in raw
nl = b'\r\n' if crlf else b'\n'
old = nl.join([
    b'      /* This must be after HAL_PIXEL_FORMAT_RGBA_8888, we only keep BGRA',
    b'       * visual if it turns out RGBA visual is not available.',
    b'       */',
    b'      {HAL_PIXEL_FORMAT_BGRA_8888, PIPE_FORMAT_BGRA8888_UNORM},',
    b'   };',
])
new = nl.join([
    b'      /* This must be after HAL_PIXEL_FORMAT_RGBA_8888, we only keep BGRA',
    b'       * visual if it turns out RGBA visual is not available.',
    b'       */',
    b'      {HAL_PIXEL_FORMAT_BGRA_8888, PIPE_FORMAT_BGRA8888_UNORM},',
    b'      /* Keep 10-bit visuals after 8-bit so legacy apps matching only color',
    b'       * sizes still select RGBA_8888 first.',
    b'       */',
    b'      {HAL_PIXEL_FORMAT_RGBA_1010102, PIPE_FORMAT_R10G10B10A2_UNORM},',
    b'   };',
])
assert raw.count(old) == 1
open(p, 'wb').write(raw.replace(old, new, 1))
print('MINIMAL_PATCH_OK crlf=', crlf)
PY
diff -u /var/tmp/platform_android.c.orig "$MESA/src/egl/drivers/dri2/platform_android.c" > "$OUT/0002-platform-android-add-rgba1010102-visual.patch" || true
cat "$OUT/0002-platform-android-add-rgba1010102-visual.patch"

echo "=== BUILD egl-rgb10 IN BIND-MOUNTED /tmp ==="
cat /var/tmp/gpu17-1221-fc-r5/mesa.sh | head -n 30
# Use unshare mount namespace to bind /var/tmp/gpu17-1221-fc-r5 onto /tmp and build egl-rgb10
unshare -m sh -c '
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /tmp
sh /tmp/eglstep.sh egl-rgb10
'
echo "=== COMPARE egl-base.so VS egl-rgb10.so ==="
python3 - <<'PY'
import subprocess, hashlib, pathlib
base = pathlib.Path('/var/tmp/gpu17-1221-fc-r5/egl-base.so')
new  = pathlib.Path('/var/tmp/gpu17-1221-fc-r5/egl-rgb10.so')
for p in (base, new):
    print(p.name, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
def elf_info(p):
    d = subprocess.check_output(['readelf', '-d', str(p)], text=True)
    needed = sorted(l.split('[')[1].split(']')[0] for l in d.splitlines() if 'NEEDED' in l)
    l = subprocess.check_output(['readelf', '-l', str(p)], text=True)
    aligns = [x.split()[-1] for x in l.splitlines() if x.strip().startswith('0x')]
    s = subprocess.check_output(['nm', '-D', '--defined-only', str(p)], text=True)
    exps = sorted(x.split()[-1] for x in s.splitlines() if x.strip())
    u = subprocess.check_output(['nm', '-D', '--undefined-only', str(p)], text=True)
    imps = sorted(x.split()[-1] for x in u.splitlines() if x.strip())
    return needed, aligns, exps, imps
nb, ab, eb, ib = elf_info(base)
nn, an, en, in_ = elf_info(new)
print('NEEDED_EQUAL:', nb == nn, nn)
print('ALIGN_NEW:', an)
print('EXPORTS_EQUAL:', eb == en, len(en))
print('IMPORTS_EQUAL:', ib == in_, len(in_))
PY
# Archive patch + keep mesa-qpr2 restored clean
cp /var/tmp/gpu17-1221-fc-r5/egl-rgb10.so "$OUT/libEGL_mesa-rgb10-qpr2.so"
sha256sum "$OUT/libEGL_mesa-rgb10-qpr2.so" > "$OUT/libEGL_mesa-rgb10-qpr2.sha256"
cp /var/tmp/platform_android.c.orig "$MESA/src/egl/drivers/dri2/platform_android.c"
rm -f /var/tmp/platform_android.c.orig
echo "MESA_QPR2_RESTORED_CLEAN"
