#!/bin/sh
set -eu
set -o pipefail
cd /build/usb35/fromsrc
export PATH=/clang-r596125/bin:/usr/bin:/bin
mkdir -p gen/include
hash=$(tail -1 api/.hash)
test "$hash" = e477897d6c4005509cadabfab42cc46cc43dab84
./aidl --lang=ndk --structured --stability vintf --version 2 --hash "$hash" --min_sdk_version 36 --out=gen --header_out=gen/include -Iapi api/android/hardware/usb/gadget/*.aidl
ls gen/android/hardware/usb/gadget/

llvm-readelf -d android.hardware.usb.gadget-service.tb371fc | grep NEEDED
export PATH="$PWD/nd30/bin:$PATH"
cxx="$PWD/nd30/bin/aarch64-linux-android36-clang++"
"$cxx" --version
cat > flags <<'FLAGS'
-std=c++20 -ffile-prefix-map=binder=/mnt/aosp17/aosp17-qpr2-work/frameworks/native/libs/binder/ndk -O2 -Wall -Wextra -Werror -fno-exceptions -fno-rtti -fvisibility=hidden -ffunction-sections -fdata-sections
-D__ANDROID_VENDOR__ -DBINDER_STABILITY_SUPPORT -Igen/include -isystem . -isystem binder/include_cpp -isystem binder/include_ndk -isystem binder/include_platform
FLAGS
printf '%s\0' gen/android/hardware/usb/gadget/*.cpp | xargs -0 -P4 -n1 "$cxx" @flags -c
out=usb35.candidate
"$cxx" @flags -static-libstdc++ -Wl,-z,relro,-z,now,-z,max-page-size=16384,--no-undefined,--gc-sections,--exclude-libs,ALL,--build-id=sha1 UsbGadget.cpp ./*.o ./libbinder_ndk.so ./libcutils.so -llog -o "$out"
llvm-readelf -d "$out" | grep NEEDED
llvm-readelf -lW "$out" | grep LOAD
llvm-readelf -h "$out" | grep AArch64
sha256sum "$out"
"$cxx" @flags -static-libstdc++ -Wl,-z,relro,-z,now,-z,max-page-size=16384,--no-undefined,--gc-sections,--exclude-libs,ALL,--build-id=sha1 orig/UsbGadget.cpp ./*.o ./libbinder_ndk.so ./libcutils.so -llog -o UG03.same
for f in UG03.same android.hardware.usb.gadget-service.tb371fc; do
 llvm-objcopy -O binary --only-section=.text "$f" "$f.text"
 sha256sum "$f" "$f.text"
done
python3 35-abi.py
