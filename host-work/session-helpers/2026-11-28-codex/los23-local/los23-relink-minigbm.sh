#!/usr/bin/env bash
set -euo pipefail
test "$#" -eq 2
input=$(realpath "$1")
out=$2
mkdir -- "$out"
sdk=/var/tmp/tb371fc-los23-graphics-android16/071-ram-probe/lib64
vendor=/root/opd2413_c35/vendor/lib64
compiler=/usr/lib/llvm-21/bin/clang++
readelf=/usr/lib/llvm-21/bin/llvm-readelf
allocator=android.hardware.graphics.allocator-service.minigbm
mapper=mapper.minigbm.so

mapfile -t exec_args < <(tr ' ' '\n' < "$input/link_args.exec.filtered" | grep -vE '(/libbinder\.so$|^$)')
mapfile -t shared_args < <(tr ' ' '\n' < "$input/link_args.sharedlib.filtered" | grep -vE '(/libbinder(_ndk)?\.so$|^$)')
readarray -t alloc_objects < <(find "$input/obj" -maxdepth 1 -type f -name '*.o' ! -name '*_Mapper.o' ! -name '*_CrosGralloc4Mapper.o' | LC_ALL=C sort)
readarray -t mapper_objects < <(find "$input/obj" -maxdepth 1 -type f -name '*.o' ! -name 'aidl_*.o' ! -name 'cros_gralloc_aidl_*.o' ! -name '*_CrosGralloc4Mapper.o' | LC_ALL=C sort)
test -f "$input/obj/cros_gralloc_mapper_stablec_Mapper.o"

graphics_deps=("$sdk/libgralloctypes.so" "$sdk/libui.so" "$sdk/libdrm.so"
               "$vendor/android.hardware.graphics.mapper@4.0.so" "$vendor/libhidlbase.so"
               "$vendor/libhwbinder.so")
"$compiler" -Wl,--as-needed -Wl,-z,defs -o "$out/$allocator" \
    "${alloc_objects[@]}" "${graphics_deps[@]}" "${exec_args[@]}"
"$compiler" -shared -Wl,--as-needed -Wl,-z,defs -Wl,-soname,mapper.minigbm.so \
    -o "$out/$mapper" \
    "${mapper_objects[@]}" "${graphics_deps[@]}" "${shared_args[@]}"

for filename in "$allocator" "$mapper"; do
    "$readelf" -h -d --dyn-syms --wide "$out/$filename" > "$out/$filename.readelf.txt"
    if grep -Fq 'Shared library: [libbinder.so]' "$out/$filename.readelf.txt"; then
        echo "Legacy libbinder dependency remains in $filename" >&2
        exit 1
    fi
    grep NEEDED "$out/$filename.readelf.txt"
done
grep -F AIMapper_loadIMapper "$out/$mapper.readelf.txt"
(cd "$out"; sha256sum "$allocator" "$mapper" > SHA256SUMS; cat SHA256SUMS)
