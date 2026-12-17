set -euo pipefail
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
base=/var/tmp/tb371fc-adreno-20261128-ubuntu/mesa
repo=$workspace/work/TB371FC-Kernel-Evolution-GPU
prefix=$base/installed/usr
arm=$base/sysroot/usr/lib/aarch64-linux-gnu
bundle=$base/runtime
cd "$base"
mkdir -p "$bundle"/{bin,lib/gbm}
aarch64-linux-gnu-gcc -std=c11 -O2 -Wall -Wextra -Werror \
    -I"$prefix/include" -I"$base/sysroot/usr/include" -I"$base/sysroot/usr/include/libdrm" \
    "$repo/scripts/check-tb371fc-adreno-render.c" -L"$prefix/lib" -L"$arm" \
    -Wl,-rpath-link,"$prefix/lib" -Wl,-rpath-link,"$arm" \
    -lEGL -lGLESv2 -lgbm -ldrm -o "$bundle/bin/check-adreno650"
install -m 0755 /usr/aarch64-linux-gnu/lib/ld-linux-aarch64.so.1 "$bundle/lib"
# This Mesa version loads its GBM backend at runtime. The backend links
# libgallium with Freedreno, so include it in the dependency walk.
install -m 0644 "$prefix/lib/gbm/dri_gbm.so" "$bundle/lib/gbm/dri_gbm.so"
queue=("$bundle/bin/check-adreno650" "$bundle/lib/gbm/dri_gbm.so")
while (( ${#queue[@]} )); do
    elf=${queue[0]}
    queue=("${queue[@]:1}")
    aarch64-linux-gnu-readelf -h "$elf" > header.tmp
    grep -q 'Machine:.*AArch64' header.tmp
    aarch64-linux-gnu-readelf -d "$elf" > dynamic.tmp
    while IFS= read -r needed; do
        [[ ! -f $bundle/lib/$needed ]] || continue
        installed=
        for directory in "$prefix/lib" "$arm" /usr/aarch64-linux-gnu/lib; do
            [[ -f $directory/$needed ]] || continue
            installed=$directory/$needed
            break
        done
        [[ -n $installed ]] || { printf 'Unresolved AArch64 runtime library %s\n' "$needed" >&2; exit 1; }
        install -m 0644 "$installed" "$bundle/lib/$needed"
        queue+=("$bundle/lib/$needed")
    done < <(sed -n 's/.*(NEEDED).*\[\([^]]*\)\].*/\1/p' dynamic.tmp)
done
aarch64-linux-gnu-readelf -l "$bundle/bin/check-adreno650" | grep 'Requesting program interpreter'
find "$bundle" -type f -printf '%P %s bytes\n' | sort
(cd "$bundle"; find bin lib -type f -print0 | sort -z | xargs -0 sha256sum) > runtime-files.sha256
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C "$bundle" -cf - bin lib | gzip -n -9 > runtime.tar.gz
sha256sum mesa_25.2.8.orig.tar.xz meson-1.7.2-*.whl runtime.tar.gz > inputs-and-runtime.sha256
stat -c '%s bytes %n' runtime.tar.gz
