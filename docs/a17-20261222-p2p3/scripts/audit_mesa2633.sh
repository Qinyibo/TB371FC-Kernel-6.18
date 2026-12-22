set -eu
G=/var/tmp/gpu17-1221-fc-r5
B=/var/tmp/mesa26-37487d7c/build
U=/var/tmp/role47-01a293b9/ubuntu
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/mesa2633
mkdir -p "$OUT"
unshare -m --propagation private sh -eu -c "
mkdir -p '$U/tmp/g17' '$U/tmp/m26b' '$U/tmp/out'
mount --bind '$G' '$U/tmp/g17'
mount --bind '$B' '$U/tmp/m26b'
mount --bind '$OUT' '$U/tmp/out'
chroot '$U' /bin/sh -eu -c '
export LD_LIBRARY_PATH=/tmp/g17/tools
STRIP=/tmp/g17/tools/llvm-strip
\$STRIP --strip-unneeded -o /tmp/out/libgallium_dri.so /tmp/m26b/src/gallium/targets/dri/libgallium_dri.so
\$STRIP --strip-unneeded -o /tmp/out/libEGL_mesa.so /tmp/m26b/src/egl/libEGL.so
\$STRIP --strip-unneeded -o /tmp/out/libGLESv2_mesa.so /tmp/m26b/src/mesa/glapi/es2api/libGLESv2_mesa.so
\$STRIP --strip-unneeded -o /tmp/out/vulkan.freedreno.so /tmp/m26b/src/freedreno/vulkan/libvulkan_freedreno.so
'
"
ls -la "$OUT/"*.so
sha256sum "$OUT/"*.so | tee "$OUT/SHA256SUMS"
python3 - "$OUT" <<'PY'
import pathlib, re, subprocess, sys
out = pathlib.Path(sys.argv[1])
v18 = {
    'libgallium_dri.so': '/root/originos6/target/vendor_v18/lib64/libgallium_dri.so',
    'libEGL_mesa.so': '/root/originos6/target/vendor_v18/lib64/egl/libEGL_mesa.so',
    'libGLESv2_mesa.so': '/root/originos6/target/vendor_v18/lib64/egl/libGLESv2_mesa.so',
    'vulkan.freedreno.so': '/root/originos6/target/vendor_v18/lib64/hw/vulkan.freedreno.so',
}
def info(p):
    ph = subprocess.check_output(['readelf', '-lW', str(p)], text=True)
    loads = [int(m.group(1), 16) for m in re.finditer(r'^\s*LOAD\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+\S+\s+0x([0-9a-f]+)', ph, re.M)]
    dyn = subprocess.check_output(['readelf', '-d', str(p)], text=True)
    son = re.findall(r'Library soname: \[([^\]]+)\]', dyn)
    needed = re.findall(r'Shared library: \[([^\]]+)\]', dyn)
    defsyms = subprocess.check_output(['nm', '-D', '--defined-only', str(p)], text=True)
    exps = {l.split()[-1] for l in defsyms.splitlines() if l.strip()}
    undsyms = subprocess.check_output(['nm', '-D', '--undefined-only', str(p)], text=True)
    und = {l.split()[-1] for l in undsyms.splitlines() if l.strip()}
    return loads, son, needed, exps, und
for name, oldp in v18.items():
    np = out / name
    ln, sn, nn, en, un = info(np)
    lo, so, no, eo, uo = info(oldp)
    print(f'=== {name} ===')
    print('  ALIGN_16K:', all(a >= 0x4000 for a in ln), [hex(a) for a in ln])
    print('  SONAME: new=', sn, 'old=', so)
    print('  NEEDED: new=', nn)
    print('  NEEDED: old=', no)
    print('  EXPORTS: new=', len(en), 'old=', len(eo), 'missing_from_new=', sorted(eo - en)[:10])
    print('  ADDED_UND:', sorted(un - uo)[:15])
    if name == 'vulkan.freedreno.so':
        print('  HAS_HMI:', 'HMI' in en)
    assert ln and all(a >= 0x4000 for a in ln), f'align fail {name}'
PY
echo "=== VERSION_STRINGS ==="
strings "$OUT/libgallium_dri.so" | grep -m 3 'Mesa 26\.3\.3' || true
strings "$OUT/vulkan.freedreno.so" | grep -m 3 'Mesa 26\.3\.3' || true
echo "MESA_26_3_3_AUDIT_DONE"