#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
test "$#" = 4
here=$(dirname "$(realpath "$0")")
bin="$1/toolchains/llvm/prebuilt/linux-x86_64/bin"
inc="$2/system/core/libcutils/include"
mkdir "$4"
build_probe() {
    "$bin/${1}36-clang" -std=c11 -O2 -Wall -Wextra -Werror -I"$inc" \
        "$here/sharedmem.c" "$2/libcutils.so" -o "$3/$1"
    sha256sum "$2/libcutils.so" "$3/$1"
}
build_probe aarch64-linux-android "$3/system/lib64" "$4"
build_probe armv7a-linux-androideabi "$3/system/lib" "$4"
