#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
export LD_LIBRARY_PATH="$W/out/host/linux-x86/lib64"
echo '=== RuntimeEffectManager.cpp 180-320 ==='
sed -n '180,320p' "$W/frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.cpp"
echo '=== JamesDSP APK badging ==='
"$W/out/host/linux-x86/bin/aapt2" dump badging "$S/jdsp-src/LightningDSP/release-artifacts/JamesDSP-v1.6.15-56-root-full-universal-release-signed.apk" 2>&1 | head -n 45
