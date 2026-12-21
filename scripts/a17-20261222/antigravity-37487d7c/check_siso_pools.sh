#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== build.tb371fc.ninja header ==="
head -n 35 "$W/out/soong/build.tb371fc.ninja"
echo "=== pool lines ==="
grep -n "^pool " "$W/out/soong/build.tb371fc.ninja" || true
echo "=== siso help ==="
"$W/prebuilts/siso/linux-x86/siso" ninja -h 2>&1 | head -n 35 || true
