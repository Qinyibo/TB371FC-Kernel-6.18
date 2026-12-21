#!/bin/sh
set -eu
G=/var/tmp/gpu17-1221-fc-r5
CHROOT=/var/tmp/role47-01a293b9/ubuntu
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa

echo "=== CHECK mesa-25.2.8 platform_android.c & compat-build ==="
grep -n -C 5 'BGRA_8888\|RGBA_1010102' "$G/mesa-25.2.8/src/egl/drivers/dri2/platform_android.c"
echo "--- check compat-build build.ninja source path ---"
grep -m 3 'platform_android.c' "$G/compat-build/build.ninja" | cut -c1-200
echo "--- check chroot GLIBC for nd30/bin/clang ---"
file "$G/nd30/bin/clang" 2>&1 || true
ls -la "$G/nd30/bin/clang" 2>&1 || true
# Restore mesa-qpr2 first (keep clean)
if [ -f /var/tmp/platform_android.c.orig ]; then
  cp /var/tmp/platform_android.c.orig "$G/mesa-qpr2/src/egl/drivers/dri2/platform_android.c"
  rm -f /var/tmp/platform_android.c.orig
fi
# Apply minimal patch to mesa-25.2.8 (actual compat-build source!) with backup
cp "$G/mesa-25.2.8/src/egl/drivers/dri2/platform_android.c" /var/tmp/m25_pa.c.orig
python3 - "$G/mesa-25.2.8/src/egl/drivers/dri2/platform_android.c" <<'PY'
import sys
p = sys.argv[1]
raw = open(p, 'rb').read()
nl = b'\r\n' if b'\r\n' in raw else b'\n'
old = nl.join([
    b'      {HAL_PIXEL_FORMAT_BGRA_8888, PIPE_FORMAT_BGRA8888_UNORM},',
    b'   };',
])
new = nl.join([
    b'      {HAL_PIXEL_FORMAT_BGRA_8888, PIPE_FORMAT_BGRA8888_UNORM},',
    b'      /* Keep 10-bit visuals after 8-bit so legacy apps matching only color',
    b'       * sizes still select RGBA_8888 first.',
    b'       */',
    b'      {HAL_PIXEL_FORMAT_RGBA_1010102, PIPE_FORMAT_R10G10B10A2_UNORM},',
    b'   };',
])
assert raw.count(old) == 1, 'anchor missing in mesa-25.2.8'
open(p, 'wb').write(raw.replace(old, new, 1))
print('PATCHED_MESA_25_2_8_OK')
PY
diff -u /var/tmp/m25_pa.c.orig "$G/mesa-25.2.8/src/egl/drivers/dri2/platform_android.c" > "$OUT/0002-mesa-25.2.8-platform-android-rgba1010102.patch" || true
cat "$OUT/0002-mesa-25.2.8-platform-android-rgba1010102.patch"

# Also check if u_gralloc_internal.c in mesa-25.2.8 supports RGBA_1010102
grep -n 'RGBA_1010102\|ABGR2101010' "$G/mesa-25.2.8/src/util/u_gralloc/"*.c || true
grep -n 'ALLOW_RGB10_CONFIGS' "$G/mesa-25.2.8/src/gallium/auxiliary/pipe-loader/driinfo_gallium.h" || true

# Build egl-rgb10 inside unshare mount namespace using Ubuntu chroot glibc
unshare -m sh -c '
set -eu
mkdir -p /var/tmp/role47-01a293b9/ubuntu/tmp
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh /tmp/eglstep.sh egl-rgb10
'
echo "=== ABI CHECK egl-base.so VS egl-rgb10.so ==="
python3 - <<'PY'
import subprocess, hashlib, pathlib
base = pathlib.Path('/var/tmp/gpu17-1221-fc-r5/egl-base.so')
new  = pathlib.Path('/var/tmp/gpu17-1221-fc-r5/egl-rgb10.so')
for p in (base, new):
    print(p.name, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
def info(p):
    d = subprocess.check_output(['readelf', '-d', str(p)], text=True)
    needed = sorted(l.split('[')[1].split(']')[0] for l in d.splitlines() if 'NEEDED' in l)
    l = subprocess.check_output(['readelf', '-l', str(p)], text=True)
    aligns = [x.split()[-1] for x in l.splitlines() if 'LOAD' in x or x.strip().startswith('0x')]
    s = subprocess.check_output(['nm', '-D', '--defined-only', str(p)], text=True)
    exps = sorted(x.split()[-1] for x in s.splitlines() if x.strip())
    u = subprocess.check_output(['nm', '-D', '--undefined-only', str(p)], text=True)
    imps = sorted(x.split()[-1] for x in u.splitlines() if x.strip())
    return needed, exps, imps, l
nb, eb, ib, _ = info(base)
nn, en, in_, ln = info(new)
print('NEEDED_EQUAL:', nb == nn, nn)
print('EXPORTS_EQUAL:', eb == en, len(en))
print('IMPORTS_EQUAL:', ib == in_, len(in_))
print('LOAD_ALIGN:', [x.strip() for x in ln.splitlines() if 'LOAD' in x or '0x0000000000004000' in x or '0x0000000000001000' in x or '0x4000' in x][:6])
PY
cp "$G/egl-rgb10.so" "$OUT/libEGL_mesa-rgb10-25.2.8.so"
sha256sum "$OUT/libEGL_mesa-rgb10-25.2.8.so" > "$OUT/libEGL_mesa-rgb10-25.2.8.sha256"
# Restore mesa-25.2.8 clean
cp /var/tmp/m25_pa.c.orig "$G/mesa-25.2.8/src/egl/drivers/dri2/platform_android.c"
rm -f /var/tmp/m25_pa.c.orig
echo "MESA_25_2_8_RESTORED_CLEAN"
