#!/usr/bin/env bash
set -euo pipefail

composer=$(realpath "${1:?supply drm_hwcomposer android-16.0.0_r3}")
interfaces=$(realpath "${2:?supply hardware/interfaces android-16.0.0_r3}")
sdk_tools=$(realpath "${3:?supply extracted SDK 36 Linux build tools}")
sdk_vendor=$(realpath "${4:?supply SDK 36 ARM64 vendor ext4}")
gsi=$(realpath "${5:?supply Android system ext4}")
toolkit=$(realpath "${6:?supply pinned AOSPless ARM64 tar.xz}")
output=${7:?supply a new build output directory}
llvm=$(realpath "${LLVM_DIR:-/usr/lib/llvm-21/bin}")

test "$(git -C "$composer" rev-parse HEAD)" = 91a1f4f5a609f4824ea837228a6067b52315c150
test "$(git -C "$interfaces" rev-parse HEAD)" = 0e2b43377d19eeaa4b9dd5d3eb0f51de4f9d2e02
printf '%s  %s\n' f792b1140861112f80c8a3a22e1af8e3eccf4910fe4449705e62d2032b713bf9 "$toolkit" \
    9cbf19cdaddff880d3312a09f20518bbb2785cbcf942c5e236b13f468b3c085e "$sdk_vendor" | sha256sum -c -
mkdir "$output"
cd "$output"
tar xf "$toolkit"
mkdir -p generated/{include,src}
frozen=(
    common/aidl/aidl_api/android.hardware.common/2
    graphics/common/aidl/aidl_api/android.hardware.graphics.common/6
    drm/common/aidl/aidl_api/android.hardware.drm.common/1
    graphics/composer/aidl/aidl_api/android.hardware.graphics.composer3/4
)
includes=()
for api in "${frozen[@]}"; do
    includes+=("-I$interfaces/$api")
done
for api in "${frozen[@]}"; do
    mapfile -t inputs < <(find "$interfaces/$api" -name '*.aidl' | sort)
    LD_LIBRARY_PATH="$sdk_tools/lib64:$sdk_tools" "$sdk_tools/aidl" \
        --lang=ndk --structured --stability=vintf --min_sdk_version=36 --version="${api##*/}" \
        --header_out=generated/include --out=generated/src "${includes[@]}" "${inputs[@]}"
done
libraries=(
    android.hardware.graphics.composer3-V4-ndk android.hardware.graphics.common-V6-ndk
    android.hardware.common-V2-ndk android.hardware.drm.common-V1-ndk
)
link_args=
for library in "${libraries[@]}"; do
    debugfs -R "dump /lib64/$library.so aospless/objs/$library.so" "$sdk_vendor"
    test -s "aospless/objs/$library.so"
    link_args+="[BASE_DIR]/objs/$library.so "
done
for library in libbinder libbinder_ndk; do
    debugfs -R "dump /system/lib64/$library.so aospless/objs/$library.vendor.so" "$gsi"
    test -s "aospless/objs/$library.vendor.so"
done
for flags in aospless/toolchain_wrapper/*.cppflags; do
    sed -i 's|^|-I[BASE_DIR]/../generated/include |' "$flags"
done
for flags in aospless/toolchain_wrapper/*.link_args; do
    sed -i "s|\[BASE_DIR\]//objs/android.hardware.graphics.composer3-V3-ndk.vendor.so|$link_args|" "$flags"
done
{
    printf "[constants]\nbase_dir='%s/aospless'\nllvm_dir='%s'\n" "$PWD" "$llvm"
    cat aospless/gen/meson_aosp_cross
} > android-arm64.cross
export PATH="$llvm:$PATH"
"${MESON:-meson}" setup build "$composer" --cross-file android-arm64.cross \
    --prefix /vendor --sysconfdir etc --buildtype debug
service=android.hardware.composer.hwc3-service.drm
ninja -C build "hwc3/$service"
mkdir -p install/bin/hw install/etc/vintf/manifest
cp "build/hwc3/$service" install/bin/hw/
cp "$composer/hwc3/hwc3-drm.xml" install/etc/vintf/manifest/
"$llvm/llvm-readelf" -h -d "install/bin/hw/$service"
sha256sum "install/bin/hw/$service" install/etc/vintf/manifest/hwc3-drm.xml
