#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Offline only. NEVER install to a connected target.
set -euo pipefail
if [[ $# != 4 ]]; then
    echo "usage: $0 clean|incremental ack_source board_source build_dir" >&2
    exit 2
fi
here=$(dirname "$(realpath "$0")")
cfg="$here/../config-audit"
src=$(realpath "$2")
board=$(realpath "$3")
dest=$(realpath -m "$4")
export ARCH=arm64 LLVM=1
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026" KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
test "$(pahole --version)" = v1.22
clang --version | grep -F r596125
test -f "$src/Makefile"
test ! -e "$src/.config"
case "$dest/" in "$src/"*|"$board/"*) exit 2 ;; esac
case "$1" in
    clean)
        mkdir "$dest"
        cd "$dest"
        mkdir src out
        tar -C "$src" --exclude=.git --exclude='*.o' --exclude='*.ko' --exclude='*.mod' \
            --exclude='*.mod.c' --exclude='*.cmd' --exclude='Module.symvers' \
            --exclude='modules.order' --exclude='.*.d' --exclude='*.o.d' -cf - . | tar -xf - -C src
        patch --batch --forward --fuzz=0 -d src -p1 < "$here/0001-ack-genksyms-private-hooks.patch"
        bash "$here/board-series.sh" src "$here/../.." "${VENUS_PATCHES:?set VENUS_PATCHES}"
        cp "$here/tb371fc_defconfig" out/.config
        bash "$here/prepare-oot.sh" "$board" "$dest/oot"
        ;;
    incremental)
        cd "$dest"
        test -f build.sha256
        # Build from this workspace, never from the original archive on incremental runs.
        ;;
    *) exit 2 ;;
esac
exec 9>.build.lock
flock -n 9
python3 "$here/source-id.py" src > source.current
diff -u "$here/src.id" source.current
(cd oot && sha256sum --strict -c "$here/oot.sha256")
make -s -C src O="$dest/out" olddefconfig
(cd out && sha256sum --strict -c "$here/config.sha256")
fw=$(sed -n 's/^CONFIG_EXTRA_FIRMWARE_DIR="\(.*\)"/\1/p' out/.config)
(cd "$fw" && sha256sum --strict -c "$cfg/firmware.sha256")
# Build IDs include DWARF paths. Keep the same virtual root for the kernel,
# in-tree modules, assembly and external drivers, regardless of checkout path.
debug_map="-fdebug-prefix-map=$dest/=/tb371fc/"
# With the pinned pahole 1.22, parallel type collection reorders BTF.
# Only the BTF pass is serial. Compile and link jobs still use all 12 slots.
# arm64's compat vDSO uses a separate compiler command and ignores KCFLAGS.
flags=(-j12 "KAFLAGS=$debug_map" "PAHOLE_FLAGS=--btf_gen_floats -j1"
       "CC_COMPAT=clang --target=arm-linux-gnueabi $debug_map")
make -C src O="$dest/out" "${flags[@]}" KCFLAGS="-Werror $debug_map" \
    Image.gz modules 2>&1 | tee build.log
test -s out/arch/arm64/boot/Image.gz
# Match in-tree Kbuild's header spelling in ACK FILE_LINE expressions.
make -C src O="$dest/out" M="$dest/oot" "${flags[@]}" \
    KCFLAGS="-Werror $debug_map -fmacro-prefix-map=$dest/src/=" modules 2>&1 | tee oot.log
python3 -B "$here/../cpustats/check-vmlinux-btf.py" out/vmlinux
find out oot -type f -name '*.ko' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > modules.sha256
sha256sum source.current modules.sha256 out/.config out/arch/arm64/boot/Image.gz out/Module.symvers \
    out/modules.order oot/Module.symvers oot/modules.order > build.sha256
cat build.sha256
