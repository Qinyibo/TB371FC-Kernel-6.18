set -euo pipefail
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
base=/var/tmp/tb371fc-adreno-20261128-ubuntu/mesa
cd "$base"
curl -fsSLo mesa_25.2.8.orig.tar.xz https://archive.ubuntu.com/ubuntu/pool/main/m/mesa/mesa_25.2.8.orig.tar.xz
sha256sum mesa_25.2.8.orig.tar.xz
tar -xf mesa_25.2.8.orig.tar.xz
top=$base/sysroot
lib=$top/usr/lib/aarch64-linux-gnu
cat > arm64.ini <<EOF
[binaries]
c = 'aarch64-linux-gnu-gcc'
cpp = 'aarch64-linux-gnu-g++'
ar = 'aarch64-linux-gnu-ar'
strip = 'aarch64-linux-gnu-strip'
pkg-config = 'pkg-config'

[properties]
needs_exe_wrapper = true
sys_root = '$top'
pkg_config_libdir = '$lib/pkgconfig'

[host_machine]
system = 'linux'
cpu_family = 'aarch64'
cpu = 'aarch64'
endian = 'little'

[built-in options]
c_args = ['-I$top/usr/include/aarch64-linux-gnu']
cpp_args = ['-I$top/usr/include/aarch64-linux-gnu']
c_link_args = ['-L$lib', '-Wl,-rpath-link,$lib']
cpp_link_args = ['-L$lib', '-Wl,-rpath-link,$lib']
EOF
meson setup build mesa-25.2.8 --cross-file arm64.ini --prefix /usr --libdir lib \
  --buildtype release --strip -Dplatforms= -Dgallium-drivers=freedreno -Dvulkan-drivers= \
  -Dglx=disabled -Degl=enabled -Dgbm=enabled -Dgles1=disabled -Dgles2=enabled \
  -Dllvm=disabled -Dshared-glapi=enabled -Dglvnd=disabled -Dvideo-codecs= \
  -Dgallium-va=disabled -Dgallium-vdpau=disabled -Dgallium-xa=disabled \
  -Dlibunwind=disabled -Dlmsensors=disabled -Dbuild-tests=false
meson compile -C build -j 8
DESTDIR="$base/installed" meson install -C build --no-rebuild
