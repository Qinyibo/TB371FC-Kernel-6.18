#!/bin/sh
set -eu
set -o pipefail
G=/var/tmp/gpu17-1221-fc-r5
M=/var/tmp/mesa26-37487d7c/mesa-26.3.3
B=/var/tmp/mesa26-37487d7c/build
T=/var/tmp/mesa26-37487d7c
AOSP=/var/tmp/role47-01a293b9/ubuntu/work
OUT=<PROJECT_ROOT>/live-1221-01a2965a-w08/mesa2633
mkdir -p "$OUT" "$T/tools" "$T/pc" "$T/libs" "$T/homedir"

# Keep glslangValidator 16.7.0 if already installed; otherwise copy emulator fallback
if [ ! -x "$T/tools/glslangValidator" ]; then
    cp "$AOSP/prebuilts/android-emulator/linux-x86_64/lib64/vulkan/glslangValidator" "$T/tools/glslangValidator"
    chmod 755 "$T/tools/glslangValidator"
fi

# Copy zstd shared lib + prepare pc file
cp "$AOSP/out/target/product/tb371fc/vendor/lib64/libzstd.so" "$T/libs/libzstd.so"
chmod 755 "$T/libs/libzstd.so"
cp -a "$G/libs/"*.so "$T/libs/"
cp -a "$G/pc/"*.pc "$T/pc/"
ZVER=$(sed -n 's/^#define ZSTD_VERSION_MAJOR *\([0-9]*\).*/\1/p' "$AOSP/external/zstd/lib/zstd.h").$(sed -n 's/^#define ZSTD_VERSION_MINOR *\([0-9]*\).*/\1/p' "$AOSP/external/zstd/lib/zstd.h").$(sed -n 's/^#define ZSTD_VERSION_RELEASE *\([0-9]*\).*/\1/p' "$AOSP/external/zstd/lib/zstd.h")
printf 'Name: libzstd\nDescription: zstd\nVersion: %s\nLibs: -lzstd\nCflags: -I/tmp/zstd_inc\n' "$ZVER" > "$T/pc/libzstd.pc"
printf 'Name: android-hwvulkan-headers\nDescription: hwvulkan\nVersion: 1.0\nLibs:\nCflags: -I/work/frameworks/native/vulkan/include\n' > "$T/pc/android-hwvulkan-headers.pc"
sed -i 's|/tmp/external+libdrm|/tmp/g17/external+libdrm|g' "$T/pc/libdrm.pc"
echo "ZSTD_VERSION=$ZVER"

# Apply the 4-line RGBA_1010102 patch cleanly (idempotent)
python3 - "$M/src/egl/drivers/dri2/platform_android.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
anchor = '      {HAL_PIXEL_FORMAT_BGRA_8888, PIPE_FORMAT_BGRA8888_UNORM},\n'
add = (
    '      /* Keep 10-bit visuals after 8-bit so legacy apps matching only color\n'
    '       * sizes still select RGBA_8888 first.\n'
    '       */\n'
    '      {HAL_PIXEL_FORMAT_RGBA_1010102, PIPE_FORMAT_R10G10B10A2_UNORM},\n'
)
if 'HAL_PIXEL_FORMAT_RGBA_1010102' not in s:
    assert s.count(anchor) == 1, 'anchor mismatch in platform_android.c'
    s = s.replace(anchor, anchor + add, 1)
    open(p, 'w').write(s)
    print('PATCHED_RGBA1010102')
else:
    print('ALREADY_PATCHED_RGBA1010102')
PY

# Verify upstream F_DUPFD_QUERY & honest Vulkan 1.3 on a6xx
grep -q 'F_DUPFD_QUERY' "$M/src/util/os_file.c"
grep -q 'VK_MAKE_VERSION(1, 3, VK_HEADER_VERSION)' "$M/src/freedreno/vulkan/tu_device.cc"

# Minimal deterministic pkg-config reading /tmp/m26/pc/*.pc inside chroot (no host pkg-config needed)
cat > "$T/tools/pkg-config" <<'PYPC'
#!/usr/bin/env python3
import os, pathlib, sys
pc_dirs = [p for p in (os.environ.get('PKG_CONFIG_LIBDIR','') + ':' + os.environ.get('PKG_CONFIG_PATH','')).split(':') if p]
if not pc_dirs:
    pc_dirs = ['/tmp/m26/pc']
args = sys.argv[1:]
if '--version' in args:
    print('0.29.2')
    sys.exit(0)
opts = [a for a in args if a.startswith('-')]
specs = [a for a in args if not a.startswith('-')]
# Drop version operators like >= 2.4.100
pkgs = []
i = 0
while i < len(specs):
    t = specs[i]
    if t in ('>=', '<=', '=', '>', '<'):
        i += 2
        continue
    pkgs.append(t)
    i += 1
def load(name):
    for d in pc_dirs:
        f = pathlib.Path(d) / f'{name}.pc'
        if f.exists():
            kv = {}
            for line in f.read_text().splitlines():
                if ':' in line:
                    k, v = line.split(':', 1)
                    kv[k.strip()] = v.strip()
            return kv
    return None
def ver_tuple(v):
    out = []
    for part in v.split('.'):
        num = ''
        for ch in part:
            if ch.isdigit(): num += ch
            else: break
        out.append(int(num) if num else 0)
    return tuple(out)
data = []
for p in pkgs:
    kv = load(p)
    if kv is None:
        sys.exit(1)
    data.append(kv)
if '--exists' in opts:
    # Check >= if present
    j = 0
    while j < len(specs):
        if specs[j] in ('>=', '<=', '=', '>', '<') and j >= 1 and j + 1 < len(specs):
            kv = load(specs[j-1])
            op, want = specs[j], ver_tuple(specs[j+1])
            got = ver_tuple(kv.get('Version', '0'))
            ok = (got >= want) if op == '>=' else (got <= want) if op == '<=' else (got == want) if op == '=' else (got > want) if op == '>' else (got < want)
            if not ok:
                sys.exit(1)
            j += 2
            continue
        j += 1
    sys.exit(0)
if '--modversion' in opts:
    for kv in data: print(kv.get('Version', ''))
    sys.exit(0)
out = []
if any(o.startswith('--cflags') for o in opts):
    for kv in data:
        if kv.get('Cflags'): out.append(kv['Cflags'])
if any(o.startswith('--libs') for o in opts):
    for kv in data:
        if kv.get('Libs'): out.append(kv['Libs'])
if any(o.startswith('--variable=') for o in opts):
    vn = next(o.split('=',1)[1] for o in opts if o.startswith('--variable='))
    for kv in data:
        if vn in kv: out.append(kv[vn])
print(' '.join(out))
PYPC
chmod 755 "$T/tools/pkg-config"

# Generate cross-file targeting NDK r30 Android 36, 16 KiB page alignment
cat > "$T/toolchain26.ini" <<'EOF'
[constants]
nd = '/tmp/g17/nd30'
target = ['--target=aarch64-linux-android36', '--sysroot=' + nd + '/sysroot']
header_flags = ['-isystem/work/frameworks/native/vulkan/include', '-isystem/tmp/g17/system+core/libcutils/include', '-isystem/tmp/g17/system+logging/liblog/include', '-isystem/tmp/g17/system+core/libsystem/include', '-isystem/tmp/g17/system+core/libsync/include', '-isystem/tmp/g17/frameworks+native/libs/nativebase/include', '-isystem/tmp/g17/frameworks+native/libs/arect/include', '-isystem/tmp/g17/frameworks+native/libs/nativewindow/include', '-isystem/tmp/g17/hardware+libhardware/include_all', '-isystem/tmp/g17/system+libbase/include']
base_flags = ['-fPIC', '-ffunction-sections', '-fdata-sections', '-ffile-prefix-map=/tmp/m26/mesa-26.3.3=mesa-26.3.3']
linker_flags = ['-fuse-ld=lld', '-Wl,-z,max-page-size=16384', '-Wl,--gc-sections', '-Wl,--as-needed', '-L/tmp/m26/libs']
[binaries]
c = [nd + '/bin/clang'] + target
cpp = [nd + '/bin/clang++'] + target
ar = '/tmp/g17/tools/llvm-ar'
strip = '/tmp/g17/tools/llvm-strip'
nm = '/tmp/g17/tools/llvm-nm'
pkg-config = '/tmp/m26/tools/pkg-config'
glslangValidator = '/tmp/m26/tools/glslangValidator'
[properties]
needs_exe_wrapper = true
pkg_config_libdir = '/tmp/m26/pc'
[built-in options]
c_args = base_flags + header_flags
cpp_args = base_flags + header_flags
c_link_args = linker_flags
cpp_link_args = linker_flags + ['-static-libstdc++']
[host_machine]
system = 'android'
cpu_family = 'aarch64'
cpu = 'aarch64'
endian = 'little'
EOF

# Build inside private mount namespace of the Ubuntu chroot (glibc python3.12 + meson 1.9.1)
rm -rf "$B"
mkdir -p "$B"
U=/var/tmp/role47-01a293b9/ubuntu
unshare -m --propagation private sh -eu -c "
mkdir -p '$U/tmp/g17' '$U/tmp/m26' '$U/tmp/zstd_inc'
mount --bind '$G' '$U/tmp/g17'
mount -o remount,bind,ro '$U/tmp/g17'
mount --bind '$T' '$U/tmp/m26'
mount --bind '$AOSP/external/zstd/lib' '$U/tmp/zstd_inc'
mount -o remount,bind,ro '$U/tmp/zstd_inc'
chroot '$U' /bin/sh -eu -c '
export HOME=/tmp/m26/homedir TMPDIR=/tmp/m26 PYTHONDONTWRITEBYTECODE=1
export PATH=/tmp/m26/tools:/tmp/g17/tools:/usr/bin:/bin
export PYTHONPATH=/tmp/g17/deps/usr/lib/python3.12/site-packages
export LD_LIBRARY_PATH=/tmp/g17/tools
export LC_ALL=C LANG=C SOURCE_DATE_EPOCH=1796963693
cd /tmp/m26
# Invoke meson via ubuntu glibc python3.12 directly
cat > /tmp/m26/tools/meson <<\"MESON\"
#!/usr/bin/python3.12
import sys
from mesonbuild import mesonmain
sys.exit(mesonmain.main())
MESON
chmod 755 /tmp/m26/tools/meson
rc=0
meson setup build mesa-26.3.3 --cross-file toolchain26.ini \
  --buildtype=release --wrap-mode=nodownload \
  -Dplatforms=android -Dplatform-sdk-version=36 -Dandroid-stub=false -Dandroid-libbacktrace=disabled \
  -Dgallium-drivers=freedreno -Dfreedreno-kmds=msm \
  -Dvulkan-drivers=freedreno \
  -Dllvm=disabled -Dglx=disabled -Dgbm=disabled \
  -Degl=enabled -Dgles1=disabled -Dgles2=enabled -Dgles-lib-suffix=_mesa -Dopengl=true \
  -Dallow-kcmp=disabled -Dlibunwind=disabled -Dzstd=enabled -Dlmsensors=disabled \
  -Dbuild-tests=false -Db_ndebug=true -Dxmlconfig=disabled -Dglvnd=disabled \
  -Dgallium-va=disabled -Dvalgrind=disabled \
  -Dperfetto=false -Dvulkan-layers= > configure.log 2>&1 || rc=\$?
if [ \$rc -ne 0 ]; then
  echo \"CONFIGURE_FAILED rc=\$rc\"
  tail -n 60 configure.log
  exit \$rc
fi
echo \"CONFIGURE_OK\"
grep -E \"version|freedreno|vulkan|zstd|kcmp|glvnd|egl|gles\" configure.log | tail -n 25
/work/prebuilts/build-tools/linux-x86/bin/ninja -j16 -C build \
  src/gallium/targets/dri/libgallium_dri.so \
  src/egl/libEGL.so \
  src/mesa/glapi/es2api/libGLESv2_mesa.so \
  src/freedreno/vulkan/libvulkan_freedreno.so > build.log 2>&1 || rc=\$?
if [ \$rc -ne 0 ]; then
  echo \"BUILD_FAILED rc=\$rc\"
  grep -E \"^FAILED|: error:|fatal error|^ld.lld: error|undefined reference|ninja: error\" build.log | head -n 30
  tail -n 25 build.log
  exit \$rc
fi
echo \"MESA_26_3_3_BUILD_OK\"
ls -la build/src/gallium/targets/dri/libgallium_dri.so build/src/egl/libEGL.so build/src/mesa/glapi/es2api/libGLESv2_mesa.so build/src/freedreno/vulkan/libvulkan_freedreno.so
'
" 2>&1 | tee "$OUT/mesa2633.log"
rc=$?
cp "$T/configure.log" "$OUT/configure.log" 2>/dev/null || true
cp "$T/build.log" "$OUT/build.log" 2>/dev/null || true
test "$rc" -eq 0
# Copy stripped artifacts with matching Android vendor filenames
LD_LIBRARY_PATH="$G/tools" "$G/tools/llvm-strip" --strip-unneeded -o "$OUT/libgallium_dri.so" "$B/src/gallium/targets/dri/libgallium_dri.so"
LD_LIBRARY_PATH="$G/tools" "$G/tools/llvm-strip" --strip-unneeded -o "$OUT/libEGL_mesa.so" "$B/src/egl/libEGL.so"
LD_LIBRARY_PATH="$G/tools" "$G/tools/llvm-strip" --strip-unneeded -o "$OUT/libGLESv2_mesa.so" "$B/src/mesa/glapi/es2api/libGLESv2_mesa.so"
LD_LIBRARY_PATH="$G/tools" "$G/tools/llvm-strip" --strip-unneeded -o "$OUT/vulkan.freedreno.so" "$B/src/freedreno/vulkan/libvulkan_freedreno.so"
sha256sum "$OUT/"*.so | tee "$OUT/SHA256SUMS"
echo MESA_26_3_3_ALL_DONE
