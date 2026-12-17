#!/usr/bin/env bash
set -euo pipefail
test "$#" -eq 3
input=$(realpath "$1")
frozen=$(realpath "$2")
out=$3
graphics=/var/tmp/tb371fc-los23-graphics-android16
base=$graphics/a16-official-archive/aospless
refs=$graphics/a16-aidl-inputs
sdk=$graphics/071-ram-probe/lib64
vendor_graphics=/var/tmp/tb371fc-los23-local-20261128/open-composer-transport/tree/lib64/tb371fc-graphics
tool=$refs/build-tools/android-16/aidl
minigbm=$graphics/minigbm
allocator=android.hardware.graphics.allocator-service.minigbm
hash=9499fec09c544e9de5be3c87125721600f8ade66
export PATH=/usr/lib/llvm-21/bin:$PATH BASE_DIR=$base

test "$(tr -d '\r\n' < "$frozen/.hash")" = "$hash"
test "$(git -C "$minigbm" rev-parse --short=8 HEAD)" = 3824dd9f
mkdir -- "$out"
out=$(realpath "$out")
mkdir "$out/include" "$out/generated"
readarray -d '' -t aidls < <(find "$frozen" -type f -name '*.aidl' -print0 | sort -z)
test "${#aidls[@]}" -eq 4
"$tool" --lang=ndk --structured --stability=vintf --min_sdk_version=36 \
    --version=2 --hash="$hash" -I"$frozen" -I"$refs/graphics-common-v6" \
    -I"$refs/hardware-common-v2" --header_out="$out/include" --out="$out/generated" "${aidls[@]}"
grep -nE 'version = 2|TRANSACTION_getInterfaceVersion|TRANSACTION_getInterfaceHash' \
    "$out/include/aidl/android/hardware/graphics/allocator/IAllocator.h"
for name in Allocator Main; do
    "$base/toolchain_wrapper/wrap_clang++" '[CPP_ARGS]' \
        -I"$out/include" -I"$minigbm" -I"$minigbm/cros_gralloc" \
        -DDRV_MSM -DHAS_DMABUF_SYSTEM_HEAP -DQCOM_DISABLE_COMPRESSED_NV12 -fPIC -fno-rtti \
        -c "$minigbm/cros_gralloc/aidl/$name.cpp" -o "$out/$name.o"
done
readarray -t core < <(find "$input/obj" -maxdepth 1 -type f -name '*.o' ! -name 'aidl_*.o' ! -name 'cros_gralloc_aidl_*.o' ! -name '*_Mapper.o' | LC_ALL=C sort)
readarray -t args < <(tr ' ' '\n' < "$input/link_args.exec.filtered" | grep -vE '(/libbinder\.so$|^$)')
test -s "$vendor_graphics/android.hardware.graphics.allocator-V2-ndk.so"
clang++ -Wl,--as-needed -Wl,-z,defs -o "$out/$allocator" \
    "${core[@]}" "$out/Allocator.o" "$out/Main.o" \
    "$vendor_graphics/android.hardware.graphics.allocator-V2-ndk.so" "$sdk/libgralloctypes.so" \
    "$sdk/libui.so" "$sdk/libdrm.so" "${args[@]}"
llvm-readelf -d "$out/$allocator" | tee "$out/dynamic.txt"
grep -Fq 'Shared library: [android.hardware.graphics.allocator-V2-ndk.so]' "$out/dynamic.txt"
if grep -Fq 'Shared library: [libbinder.so]' "$out/dynamic.txt"; then exit 1; fi
sha256sum "$out/$allocator"
