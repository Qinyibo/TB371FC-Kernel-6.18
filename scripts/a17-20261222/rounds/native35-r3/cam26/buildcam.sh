#!/bin/sh
set -eu
set -o pipefail
export LC_ALL=C PATH=/build/usb35/nd30/bin:/clang-r596125/bin:/usr/bin:/bin:/sbin:/usr/sbin
cd /build/cam26
bind=/build/usb35/fromsrc/binder
aidl=/build/usb35/fromsrc/aidl
if [ "$1" = gen ];then
 mkdir -p gen/include gen/cpp
 opts=
 for p in api/*;do opts="$opts -I$p"; done
 for p in api/*;do
  name=$(basename "$p")
  case "$name" in
  android.hardware.camera.device|android.hardware.camera.provider) version=4;;
  android.hardware.camera.metadata) version=3;;
  android.hardware.graphics.common) version=7;;
  android.hardware.common) version=2;;
  *) version=1;;
  esac
  hash=$(tail -1 "$p/.hash")
  echo "$p v$version $hash"
  "$aidl" --lang=ndk --structured --stability vintf --version "$version" --hash "$hash" --min_sdk_version 36 --out=gen/cpp --header_out=gen/include $opts $(find "$p" -type f -name '*.aidl'|sort)
 done
fi
echo '-std=c++20 -Wall -Wextra -Werror -Wno-missing-designated-field-initializers -Wno-sign-compare -O3 -fno-exceptions -fno-rtti -ffunction-sections -fdata-sections -fvisibility-inlines-hidden -D__ANDROID_VENDOR__ -DBINDER_STABILITY_SUPPORT -DANDROID -D__ANDROID_VNDK__ -D_FORTIFY_SOURCE=2 -fstack-protector-strong -fPIE -Wformat -Werror=format-security -Wno-unused-command-line-argument -fno-strict-aliasing' > flags
echo "-isystem site -isystem $bind/include_cpp -isystem $bind/include_ndk -isystem $bind/include_platform -isystem gen/include" >> flags
for p in h/*;do echo "-isystem $p" >> flags;done
echo "-ffile-prefix-map=$bind=/mnt/aosp17/aosp17-qpr2-work/frameworks/native/libs/binder/ndk" >> flags
cxx=/build/usb35/nd30/bin/aarch64-linux-android36-clang++
if [ "$1" = gen ] || [ "$1" = test ];then
 for f in original/CameraProvider.cpp original/CamssSensor.cpp NativeHandle.cpp;do
  "$cxx" @flags -fsyntax-only -ferror-limit=4 "$f" > "$(basename "$f").issues" 2>&1 || cat "$(basename "$f").issues"
 done
 exit 0
fi
src=$1
out=$2
test -f "$src/CameraProvider.cpp"
mkdir -p "$out"
printf '%s\0' "$src/CameraProvider.cpp" "$src/CamssSensor.cpp" "$src/main.cpp" NativeHandle.cpp | xargs -0 -P4 -n1 /bin/sh -c '"$1" @flags -c "$3" -o "$2/$(basename "$3").o"' sh "$cxx" "$out"
libs=$(llvm-readelf -d installed | awk '/NEEDED/ {gsub(/[][]/,"",$5); if ($5!="libm.so" && $5!="libdl.so" && $5!="libc.so") {if ($5=="liblog.so") print "-llog"; else print "libs/"$5}}')
"$cxx" @flags -nostdlib++ -pie -Wl,-z,relro,-z,now,-z,max-page-size=16384,--no-undefined,--gc-sections,--exclude-libs,ALL,--build-id=sha1,--no-as-needed "$out"/CamssSensor.cpp.o "$out"/CameraProvider.cpp.o "$out"/main.cpp.o "$out"/NativeHandle.cpp.o -L/build/usb35/runtime $libs -lm -ldl -o "$out/service"
llvm-strip --strip-all -o "$out/service.stripped" "$out/service"
sha256sum "$out/service.stripped"
llvm-readelf -h "$out/service.stripped"|grep AArch64
