#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
{
  echo "=== surfaceflinger ninja target ==="
  grep -n -m 5 "/surfaceflinger:" "$W/out/soong/build.tb371fc"*.ninja | grep 'android_arm64' || true
  echo "=== libtonemap_test ninja target ==="
  grep -n -m 5 "/libtonemap_test:" "$W/out/soong/build.tb371fc"*.ninja | grep 'android_arm64' || true
  echo "=== libtonemap.a ninja target ==="
  grep -n -m 5 "/libtonemap.a:" "$W/out/soong/build.tb371fc"*.ninja | grep 'android_arm64' || true
} > "$S/find_sf_ninja.txt" 2>&1
echo OK
