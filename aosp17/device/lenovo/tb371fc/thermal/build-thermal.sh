#!/usr/bin/env bash
set -euo pipefail
test "$#" = 3
a=$(realpath "$1")
nd=$(realpath "$2")

here=$(dirname "$(realpath "$0")")
mkdir "$3"
cd "$3"
api="$a/hardware/interfaces/thermal/aidl/aidl_api/android.hardware.thermal/3"
hash=$(tail -1 "$api/.hash")
test "$hash" = 4c4fc474c40b64963eb8d78b713b1095fecd72f0
binder="$a/frameworks/native/libs/binder/ndk"
mkdir -p gen/include
"$a/out/host/linux-x86/bin/aidl" --lang=ndk --structured --stability vintf --version 3 --hash "$hash" --min_sdk_version 36 --out=gen --header_out=gen/include -I"$api" "$api"/android/hardware/thermal/*.aidl
cat > flags <<EOF
-std=c++20 -O2 -Wall -Wextra -Werror -fno-exceptions -fno-rtti -fvisibility=hidden -ffunction-sections -fdata-sections
-D__ANDROID_VENDOR__ -DBINDER_STABILITY_SUPPORT -Igen/include -isystem $binder/include_cpp -isystem $binder/include_ndk -isystem $binder/include_platform
EOF
cxx="$nd/bin/aarch64-linux-android36-clang++"
printf '%s\0' gen/android/hardware/thermal/*.cpp |xargs -0 -P4 -n1 "$cxx" @flags -c
"$cxx" @flags -static-libstdc++ -Wl,-z,relro,-z,now,-z,max-page-size=16384,--no-undefined,--gc-sections,--exclude-libs,ALL,--build-id=sha1 "$here/Thermal.cpp" ./*.o "$a/out/target/product/tb371fc/system/lib64/libbinder_ndk.so" -llog -o android.hardware.thermal-service.tb371fc
"$nd/bin/llvm-readelf" -d android.hardware.thermal-service.tb371fc |grep NEEDED
sha256sum android.hardware.thermal-service.tb371fc
