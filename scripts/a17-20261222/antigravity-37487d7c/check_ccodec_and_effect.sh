#!/usr/bin/env bash
set -euo pipefail
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. Check how device/lenovo/tb371fc builds audio & v4l2_codec2 ==="
grep -rn "com\.android\.hardware\.audio\|libv4l2_codec2" "$W/device/lenovo/tb371fc" || true
echo "=== 2. Check Codec2 standard HEVC SEI HDR10+ / Dynamic metadata in DecodeComponent ==="
nl -ba "$W/external/v4l2_codec2/components/DecodeComponent.cpp" | sed -n '50,95p;520,565p'
echo "=== 3. Check EffectImpl.cpp setParameter / open / mImplContext ==="
grep -n -C 8 "createContext\|mImplContext = " "$W/hardware/interfaces/audio/aidl/default/EffectImpl.cpp" | head -n 35 || true
echo "=== 4. Check CCodec.cpp how C2StreamHdrDynamicMetadataInfo is mapped to MediaFormat & GraphicBuffer ==="
nl -ba "$W/frameworks/av/media/codec2/sfplugin/CCodec.cpp" | sed -n '3315,3390p'
echo "=== 5. Check vendor/lib64/libv4l2_codec2_components.so build timestamp & if vendor-tu03-hwc02-dc has apex ==="
cat "$W/device/lenovo/tb371fc/device.mk" | head -n 80
