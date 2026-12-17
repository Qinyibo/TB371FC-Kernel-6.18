#!/usr/bin/env bash
# Run after build-thermal.sh. Reuse exactly the V3 bindings under test.
set -euo pipefail
test "$#" = 3
a=$(realpath "$1")
nd=$(realpath "$2")
src=$(dirname "$(realpath "$0")")
cd "$3"
"$nd/bin/aarch64-linux-android36-clang++" @flags -static-libstdc++ \
    -Wl,-z,relro,-z,now,-z,max-page-size=16384,--no-undefined,--gc-sections,--exclude-libs,ALL,--build-id=sha1 \
    "$src/ThermalProbe.cpp" ./*.o "$a/out/target/product/tb371fc/system/lib64/libbinder_ndk.so" \
    -llog -o thermal-probe
sha256sum thermal-probe
