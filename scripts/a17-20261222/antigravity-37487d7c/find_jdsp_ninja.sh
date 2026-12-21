#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== ninja target for libjamesdspaidl ==="
  grep -n -m 5 "libjamesdspaidl.so:" "$W/out/soong/build.tb371fc"*.ninja || true
  echo "=== ninja binary ==="
  ls -la "$W/prebuilts/build-tools/linux-x86/bin/ninja" "$W/prebuilts/siso/linux-x86/siso" 2>&1 || true
  echo "=== libion.so duplicate ==="
  sed -n '292188,292202p' "$W/out/soong/installs-tb371fc.mk" || true
  echo "=== check existing libjamesdspaidl ==="
  ls -la "$W/out/target/product/tb371fc/vendor/lib64/soundfx/libjamesdspaidl.so" 2>&1 || true
  echo "=== check signapk.jar ==="
  ls -la "$W/out/host/linux-x86/framework/signapk.jar" 2>&1 || true
} > "$S/find_jdsp_ninja.txt" 2>&1
echo OK
