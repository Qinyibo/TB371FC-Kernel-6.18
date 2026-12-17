#!/usr/bin/env bash
set -euo pipefail
a=$(realpath "$1")
nd=$(realpath "$2")
src=$(dirname "$(realpath "$0")")
mkdir "$3"
cd "$3"
api="$a/hardware/interfaces/usb/gadget/aidl/aidl_api/android.hardware.usb.gadget/2"
hash=$(tail -1 "$api/.hash")
test "$hash" = e477897d6c4005509cadabfab42cc46cc43dab84
binder="$a/frameworks/native/libs/binder/ndk"
mkdir -p gen/include
"$a/out/host/linux-x86/bin/aidl" --lang=ndk --structured --stability vintf --version 2 --hash "$hash" --min_sdk_version 36 --out=gen --header_out=gen/include -I"$api" "$api"/android/hardware/usb/gadget/*.aidl
cat > flags <<EOF
-std=c++20 -O2 -Wall -Wextra -Werror -fno-exceptions -fno-rtti -fvisibility=hidden -ffunction-sections -fdata-sections
-D__ANDROID_VENDOR__ -DBINDER_STABILITY_SUPPORT -Igen/include -isystem $binder/include_cpp -isystem $binder/include_ndk -isystem $binder/include_platform
EOF
cxx="$nd/bin/aarch64-linux-android36-clang++"
printf '%s\0' gen/android/hardware/usb/gadget/*.cpp | xargs -0 -P4 -n1 "$cxx" @flags -c
out=android.hardware.usb.gadget-service.tb371fc
"$cxx" @flags -static-libstdc++ -Wl,-z,relro,-z,now,-z,max-page-size=16384,--no-undefined,--gc-sections,--exclude-libs,ALL,--build-id=sha1 "$src/UsbGadget.cpp" ./*.o "$a/out/target/product/tb371fc/system/lib64/libbinder_ndk.so" -llog -o "$out"
"$nd/bin/llvm-readelf" -d "$out" |grep NEEDED
sha256sum "$out"
