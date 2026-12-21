#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. TB371FCFramework RRO in AOSP tree ==="
cat "$W/device/lenovo/tb371fc/rro/TB371FCFramework/res/values/config.xml" 2>&1 || true
ls -la "$W/device/lenovo/tb371fc/rro/TB371FCFramework/" 2>&1 || true
echo "=== 2. Check existing built TB371FCFramework & libhwui.so ==="
ls -la "$W/out/target/product/tb371fc/vendor/overlay/" 2>&1 || true
ls -la "$W/out/target/product/tb371fc/system/lib64/libhwui.so" 2>&1 || true
echo "=== 3. Check v4l2_codec2 HEVC encoder support ==="
grep -rn -i 'hevc.*enc\|VIDEO_CODING_HEVC\|V4L2_PIX_FMT_HEVC' "$W/external/v4l2_codec2/components/" "$W/external/v4l2_codec2/v4l2/" 2>/dev/null | head -n 30
echo "=== 4. Check device/lenovo/tb371fc media_codecs & power/perf/sf props ==="
ls -la "$W/device/lenovo/tb371fc/" 2>&1 | head -n 35
grep -rn -i -E 'refresh_rate|hevc|encoder|vulkan|egl|surfaceflinger|gpu' "$W/device/lenovo/tb371fc/BoardConfig.mk" "$W/device/lenovo/tb371fc/device.mk" 2>/dev/null | head -n 40
