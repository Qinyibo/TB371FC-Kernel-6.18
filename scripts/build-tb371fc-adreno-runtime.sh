#!/usr/bin/env bash
set -euo pipefail

if (( $# != 4 )); then
    printf 'Usage: %s mesa-25.2.8-source meson-1.7.2-python-dir ubuntu-arm64-sysroot new-output-dir\n' "$0" >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd)
source_dir=$(realpath -e -- "$1")
export PYTHONPATH=$(realpath -e -- "$2")
sysroot=$(realpath -e -- "$3")
output=$(realpath -m -- "$4")
meson=(python3 -m mesonbuild.mesonmain)
test "$("${meson[@]}" --version)" = 1.7.2
test "$(<"$source_dir/VERSION")" = 25.2.8
mkdir -- "$output"
cd "$output"

arm_lib=$sysroot/usr/lib/aarch64-linux-gnu
cross_lib=/usr/aarch64-linux-gnu/lib
cat > arm64.ini <<EOF
[binaries]
c = 'aarch64-linux-gnu-gcc'
cpp = 'aarch64-linux-gnu-g++'
ar = 'aarch64-linux-gnu-ar'
strip = 'aarch64-linux-gnu-strip'
pkg-config = 'pkg-config'

[properties]
needs_exe_wrapper = true
sys_root = '$sysroot'
pkg_config_libdir = '$arm_lib/pkgconfig'

[host_machine]
system = 'linux'
cpu_family = 'aarch64'
cpu = 'aarch64'
endian = 'little'

[built-in options]
c_args = ['-I$sysroot/usr/include/aarch64-linux-gnu']
cpp_args = ['-I$sysroot/usr/include/aarch64-linux-gnu']
c_link_args = ['-L$arm_lib', '-Wl,-rpath-link,$arm_lib']
cpp_link_args = ['-L$arm_lib', '-Wl,-rpath-link,$arm_lib']
EOF
"${meson[@]}" setup build "$source_dir" --cross-file arm64.ini --prefix /usr --libdir lib \
    --wrap-mode=nofallback --buildtype release --strip -Dxmlconfig=disabled -Dfreedreno-kmds=msm \
    -Dplatforms= -Dgallium-drivers=freedreno -Dvulkan-drivers= -Dglx=disabled -Degl=enabled \
    -Dgbm=enabled -Dgles1=disabled -Dgles2=enabled -Dllvm=disabled -Dglvnd=disabled \
    -Dvideo-codecs= -Dgallium-va=disabled -Dlibunwind=disabled -Dlmsensors=disabled -Dbuild-tests=false
"${meson[@]}" compile -C build -j "${JOBS:-$(nproc)}"
DESTDIR="$output/installed" "${meson[@]}" install -C build --no-rebuild

prefix=$output/installed/usr
bundle=$output/runtime
mkdir -p "$bundle"/{bin,lib/gbm}
aarch64-linux-gnu-gcc -std=c11 -O2 -Wall -Wextra -Werror \
    -I"$prefix/include" -I"$sysroot/usr/include" -I"$sysroot/usr/include/libdrm" \
    "$here/check-tb371fc-adreno-render.c" -L"$prefix/lib" -L"$arm_lib" \
    -Wl,-rpath-link,"$prefix/lib" -Wl,-rpath-link,"$arm_lib" \
    -lEGL -lGLESv2 -lgbm -ldrm -o "$bundle/bin/check-adreno650"
install -m 0755 "$cross_lib/ld-linux-aarch64.so.1" "$bundle/lib"
# Mesa loads the GBM backend by name. Its dependency chain supplies Freedreno.
install -m 0644 "$prefix/lib/gbm/dri_gbm.so" "$bundle/lib/gbm/dri_gbm.so"
queue=("$bundle/bin/check-adreno650" "$bundle/lib/gbm/dri_gbm.so")
while (( ${#queue[@]} )); do
    elf=${queue[0]}
    queue=("${queue[@]:1}")
    header=$(aarch64-linux-gnu-readelf -h "$elf")
    grep -q 'Machine:.*AArch64' <<< "$header"
    dynamic=$(aarch64-linux-gnu-readelf -d "$elf")
    while IFS= read -r needed; do
        [[ ! -f $bundle/lib/$needed ]] || continue
        for directory in "$prefix/lib" "$arm_lib" "$cross_lib"; do
            if [[ -f $directory/$needed ]]; then
                install -m 0644 "$directory/$needed" "$bundle/lib/$needed"
                queue+=("$bundle/lib/$needed")
                break
            fi
        done
        if [[ ! -f $bundle/lib/$needed ]]; then
            printf 'Unresolved AArch64 runtime library %s\n' "$needed" >&2
            exit 1
        fi
    done < <(sed -n 's/.*(NEEDED).*\[\([^]]*\)\].*/\1/p' <<< "$dynamic")
done
(cd "$bundle"; find bin lib -type f -print0 | sort -z | xargs -0 sha256sum) > runtime-files.sha256
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C "$bundle" -cf - bin lib |
    gzip -n -9 > runtime.tar.gz
sha256sum runtime.tar.gz
