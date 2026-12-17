#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    printf 'Usage: %s AOSP_TREE ABSOLUTE_ABI_LIBRARY_DIR\n' "$0" >&2
    exit 2
fi
base=$(realpath "$2")
cd "$1"
clang=prebuilts/clang/host/linux-x86/clang-r596125/bin
obj=out/soong/.intermediates
abi=android_vendor_arm64_armv8-a
archive=$obj/device/generic/goldfish/wifi/wifi_hal/libwifi-hal-emu/${abi}_static/libwifi-hal-emu.a
crt=$obj/bionic/libc
runtime=$("$clang/clang++" --target=aarch64-linux-android37 -print-libgcc-file-name)
test -f "$runtime"
test ! -e "$base/libwifi-hal-emu.linked.so"
"$clang/clang++" --target=aarch64-linux-android37 -fuse-ld=lld -nostdlib -shared \
  -Wl,-z,noexecstack,-z,relro,-z,now,-z,max-page-size=16384 \
  -Wl,--no-undefined,--no-undefined-version,--exclude-libs,libclang_rt.builtins-aarch64-android.a \
  -Wl,--build-id=md5,--gc-sections,--pack-dyn-relocs=android+relr,-soname,libwifi-hal-emu.so \
  "$crt/crtbegin_so/$abi/crtbegin_so.o" \
  -Wl,--whole-archive "$archive" -Wl,--no-whole-archive \
  "$runtime" "$base/libnl.so" "$base/libcutils.so" "$base/liblog.so" "$base/libc++.so" \
  "$base/libc.so" "$base/libdl.so" "$base/libm.so" \
  "$crt/crtend_so/$abi/crtend_so.o" "$crt/crt_pad_segment/$abi/crt_pad_segment.o" \
  -o "$base/libwifi-hal-emu.linked.so"
"$clang/llvm-nm" -D --defined-only "$base/libwifi-hal-emu.linked.so" | grep -E ' T init_wifi_vendor_hal_func_table$'
if "$clang/llvm-nm" -D --undefined-only "$base/libwifi-hal-emu.linked.so" | grep -F __aarch64_ldadd4_acq_rel; then
  echo "Compiler builtin still unresolved" >&2
  exit 1
fi
"$clang/llvm-readelf" -d "$base/libwifi-hal-emu.linked.so" | grep NEEDED
sha256sum "$base/libwifi-hal-emu.linked.so"
