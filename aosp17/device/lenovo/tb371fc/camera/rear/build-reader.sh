#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Run at the A17 root after generating the board graph with m nothing.
set -euo pipefail
test "$TARGET_PRODUCT" = tb371fc
test "$TARGET_RELEASE" = trunk_staging
test "$TARGET_BUILD_VARIANT" = userdebug
test -f device/lenovo/tb371fc/camera/rear/Android.bp
module=tb371fc_camss_reader_test
dir=out/soong/.intermediates/device/lenovo/tb371fc/camera/rear
target="$dir/$module/android_vendor_arm64_armv8-a/$module"
prebuilts/build-tools/linux-x86/bin/ninja -f out/combined-tb371fc.ninja -j4 "$target"
test ! -e "out/target/product/tb371fc/vendor/bin/$module"
sha256sum "$dir/libtb371fc_camss_rear/android_vendor_arm64_armv8-a_static/libtb371fc_camss_rear.a" "$target"
