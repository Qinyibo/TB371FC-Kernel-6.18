#!/usr/bin/env bash
set -euo pipefail

helper=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(realpath "${1:?supply the test-071 AOSPless build tree}")
system=$(realpath "${2:?supply the verified LOS23 system.raw}")
binary=$(realpath -m "${3:?supply the output binary path}")
build=$(mktemp -d /var/tmp/tb371fc-ahb-probe.XXXXXXXX)
debugfs -R "dump /system/lib64/libnativewindow.so $build/libnativewindow.so" "$system"
test -s "$build/libnativewindow.so"

export BASE_DIR="$root" PATH=/usr/lib/llvm-21/bin:/usr/bin:/bin
include=$root/includes/frameworks/native/libs
"$root/toolchain_wrapper/wrap_clang" '[C_ARGS]' -O2 -Wall -Wextra -Werror \
    -isystem "$include/nativewindow/include" -isystem "$include/arect/include" \
    -c "$helper/tb371fc-android-buffer-probe.c" -o "$build/probe.o"
clang --target=aarch64-linux-android36 -fuse-ld=lld -nostdlib -pie \
    -Wl,--allow-shlib-undefined,--dynamic-linker=/system/bin/linker64 \
    "$root/objs/crtbegin_dynamic.o" "$build/probe.o" "$build/libnativewindow.so" \
    "$root/objs/libc.vendor.so" "$root/objs/crtend_android.o" -o "$binary"
llvm-readelf -h -d "$binary" | grep -E 'Class:|Machine:|NEEDED'
sha256sum "$binary"
