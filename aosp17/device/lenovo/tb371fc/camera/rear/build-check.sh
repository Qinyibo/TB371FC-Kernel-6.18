#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
: "${1:?NDK LLVM prebuilt directory}" "${2:?new output directory}"
ndk=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
cd "$(dirname "$0")"
grep -Fx 'based on r574158c' "$ndk/AndroidVersion.txt"
g++ -std=c++20 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined \
    -fno-sanitize-recover=all -no-pie Preview.cpp RenderTest.cpp -o "$out/render-test"
"$out/render-test"
"$ndk/bin/aarch64-linux-android36-clang++" -std=c++20 -Wall -Wextra -Werror \
    -O3 -fno-exceptions -fno-rtti -Wl,-z,max-page-size=16384 -static-libstdc++ \
    Rear.cpp Preview.cpp PreviewTest.cpp -landroid -o "$out/rear-ahb"
"$ndk/bin/aarch64-linux-android36-clang++" -std=c++20 -Wall -Wextra -Werror \
    -O3 -fno-exceptions -fno-rtti -Wl,-z,max-page-size=16384 -static-libstdc++ \
    Rear.cpp MeterTest.cpp -o "$out/rear-meter"
sha256sum "$out/rear-ahb" "$out/rear-meter"
