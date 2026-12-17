#!/usr/bin/env bash
# Build in a new O= tree. Supply an already patched TB371FC source tree.
set -euo pipefail
test "$#" -eq 5
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
base=$(realpath "$2")
packages=$(realpath "$3")
llvm=$(realpath "$4")
dir=$(realpath -m "$5")
mkdir "$dir"
cd "$dir"
sha256sum -c <<SUM
39f5f63f31fc7793f939e05a8863ffd6e18ac2073d5f17b3d9ea9cd847faa76b  $base/.config
9df040bf90628d82083fe1bac66863ff9d9720f7befc262b82b4fdb41cc2ec91  $src/drivers/gpu/drm/msm/dsi/dsi.c
1a92723563c723e2f434ba6c649e17ba412002fc1ea8f2d1eb40415674514a34  $packages/pahole_1.22-8_amd64.deb
cd9dc6dd6bff04ff17e7bd694349f48693cb411ed0922f85738870cb24b12f77  $packages/libbpf0_0.5.0-1_amd64.deb
SUM
dpkg-deb -x "$packages/pahole_1.22-8_amd64.deb" tools
dpkg-deb -x "$packages/libbpf0_0.5.0-1_amd64.deb" tools
export ARCH=arm64 LLVM=1
export PATH="$dir/tools/usr/bin:$llvm:/usr/bin:/bin"
export LD_LIBRARY_PATH="$dir/tools/usr/lib/x86_64-linux-gnu"
export KBUILD_BUILD_TIMESTAMP='Fri Dec 11 12:34:53 CST 2026'
export KBUILD_BUILD_VERSION=4
stamp="$base/include/generated/compile.h"
KBUILD_BUILD_USER=$(awk -F'"' '/^#define LINUX_COMPILE_BY / {print $2}' "$stamp")
KBUILD_BUILD_HOST=$(awk -F'"' '/^#define LINUX_COMPILE_HOST / {print $2}' "$stamp")
test -n "$KBUILD_BUILD_USER"
test -n "$KBUILD_BUILD_HOST"
export KBUILD_BUILD_USER KBUILD_BUILD_HOST
test "$(pahole --version)" = v1.22
clang --version | grep -F 'r596125'
mkdir out
cp "$base/.config" out/.config
cd "$src"
obj="$dir/out"
scripts/config --file "$obj/.config" -d DEBUG_INFO_REDUCED -e DEBUG_INFO_BTF -d DEBUG_INFO_BTF_MODULES
make O="$obj" olddefconfig
scripts/diffconfig "$base/.config" "$obj/.config" | tee "$dir/btf.diff"
grep -x 'CONFIG_DEBUG_INFO_BTF=y' "$obj/.config"
grep -x '# CONFIG_DEBUG_INFO_BTF_MODULES is not set' "$obj/.config"
scripts/kconfig/merge_config.sh -m -O "$obj" "$obj/.config" "$here/../perfetto/perfetto.config"
make O="$obj" olddefconfig
scripts/diffconfig "$base/.config" "$obj/.config" | tee "$dir/config.diff"
echo "4ab9a21a70fbf35e8f88245f5ce5bed6a0f83e83d33c1618481ee682ba588f27  $obj/.config" | sha256sum -c -
make O="$obj" -j"${JOBS:-4}" KCFLAGS=-Werror kernel/module/version.o
grep -x '#SYMVER module_layout 0x97e160b5' "$obj/kernel/module/.version.o.cmd"
make O="$obj" -j"${JOBS:-4}" KCFLAGS=-Werror Image.gz modules
cmp "$base/include/config/kernel.release" "$obj/include/config/kernel.release"
python3 "$here/check-vmlinux-btf.py" "$obj/vmlinux"
sha256sum "$obj"/{.config,Module.symvers,arch/arm64/boot/Image.gz}
