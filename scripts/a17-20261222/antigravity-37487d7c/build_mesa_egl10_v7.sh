#!/bin/sh
set -eu
G=/var/tmp/gpu17-1221-fc-r5
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa
if [ ! -f /var/tmp/m25_pa.c.orig ]; then echo "missing orig"; exit 1; fi
# Note: only platform_android.c was touched; bind-mount ubuntu python3 + mako via PYTHONPATH inside private namespace
unshare -m sh -c '
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
# Let /tmp/deps/usr/bin/python3.12 invoke Ubuntu glibc python3 (pure python mako/etc. via PYTHONPATH)
mount --bind /var/tmp/role47-01a293b9/ubuntu/usr/bin/python3.12 /var/tmp/role47-01a293b9/ubuntu/tmp/deps/usr/bin/python3.12
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -c "
set -eu
cd /tmp
export HOME=/tmp/homedir TMPDIR=/tmp PYTHONDONTWRITEBYTECODE=1
export PATH=/tmp/tools:/tmp/deps/usr/bin:/usr/bin:/bin
export PYTHONPATH=/tmp/deps/usr/lib/python3.12/site-packages
export LD_LIBRARY_PATH=/tmp/tools
export LC_ALL=C LANG=C SOURCE_DATE_EPOCH=1764806400
# Avoid overwriting egl-base.so; only rebuild platform_android.c.o + relink src/egl/libEGL.so!
touch compat-build/src/git_sha1.h 2>/dev/null || true
/work/prebuilts/build-tools/linux-x86/bin/ninja -j4 -C compat-build src/egl/libEGL.so > egl-rgb10.log 2>&1 || { tail -n 30 egl-rgb10.log; exit 1; }
cp compat-build/src/egl/libEGL.so egl-rgb10.so
tail -n 6 egl-rgb10.log
"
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
print('LOAD_SEGMENTS:')
for x in ln.splitlines():
    if 'LOAD' in x or '0x4000' in x or '0x1000' in x:
        print(' ', x.strip())
PY
cp "$G/egl-rgb10.so" "$OUT/libEGL_mesa-rgb10-25.2.8.so"
sha256sum "$OUT/libEGL_mesa-rgb10-25.2.8.so" > "$OUT/libEGL_mesa-rgb10-25.2.8.sha256"
cp /var/tmp/m25_pa.c.orig "$G/mesa-25.2.8/src/egl/drivers/dri2/platform_android.c"
rm -f /var/tmp/m25_pa.c.orig
echo "MESA_25_2_8_RESTORED_CLEAN"
