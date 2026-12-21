#!/bin/sh
W=/var/tmp/role47-01a293b9/ubuntu/work
echo '=== RuntimeEffectManager.cpp ==='
sed -n '1,180p' "$W/frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.cpp"
echo '=== shaders.cpp uniform handling ==='
grep -n -C 12 'generateShaderSkSLUniforms\|generateLinearEffectShader' "$W/frameworks/native/libs/shaders/shaders.cpp" | head -n 60
echo '=== BUILD PROGRESS ==='
tail -n 12 /var/tmp/sys-hdr10p-37487d7c/build.log
grep -n -E 'FAILED:|error:' /var/tmp/sys-hdr10p-37487d7c/build.log | tail -n 15
echo '=== APK TOOLS ==='
ls -la "$W/out/host/linux-x86/bin/aapt2" "$W/build/make/target/product/security/testkey.pk8" "$W/out/host/linux-x86/framework/apksigner.jar" "$W/prebuilts/sdk/tools/linux/lib/apksigner.jar" 2>&1 || true
