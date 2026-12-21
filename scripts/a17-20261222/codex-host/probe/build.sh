#!/bin/sh
set -eu
"$NDK/bin/clang" --target=aarch64-linux-android36 --sysroot="$NDK/sysroot" -fuse-ld=lld -std=c11 -O2 -Wall -Wextra -Werror -fPIC -fvisibility=hidden -DVK_USE_PLATFORM_ANDROID_KHR -shared -Wl,-z,max-page-size=16384,-z,now,-z,relro,--no-undefined,-soname,libcolor.so color.c display.c -landroid -lvulkan -llog -o libcolor.so
