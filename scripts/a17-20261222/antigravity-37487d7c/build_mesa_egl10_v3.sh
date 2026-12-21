#!/bin/sh
set -eu
G=/var/tmp/gpu17-1221-fc-r5
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/gpu17/mesa
ls -la "$G/libs/"

# Ensure patch is applied to mesa-25.2.8 (already applied above if m25_pa.c.orig exists)
if [ ! -f /var/tmp/m25_pa.c.orig ]; then
  echo "ERROR: m25_pa.c.orig missing"
  exit 1
fi

unshare -m sh -c '
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -c "
set -eu
export LD_LIBRARY_PATH=/tmp/libs
sh /tmp/eglstep.sh egl-rgb10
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
print('LOAD_ALIGN:', [x.strip() for x in ln.splitlines() if 'LOAD' in x or '0x4000' in x or '0x1000' in x][:8])
PY
cp "$G/egl-rgb10.so" "$OUT/libEGL_mesa-rgb10-25.2.8.so"
sha256sum "$OUT/libEGL_mesa-rgb10-25.2.8.so" > "$OUT/libEGL_mesa-rgb10-25.2.8.sha256"
# Restore mesa-25.2.8 clean
cp /var/tmp/m25_pa.c.orig "$G/mesa-25.2.8/src/egl/drivers/dri2/platform_android.c"
rm -f /var/tmp/m25_pa.c.orig
echo "MESA_25_2_8_RESTORED_CLEAN"
