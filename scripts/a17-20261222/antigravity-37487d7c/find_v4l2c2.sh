#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== Locate v4l2_codec2 source ==="
find "$W/external" "$W/vendor/lenovo" "$W/device/lenovo" "$W/hardware" -maxdepth 3 -iname "*v4l2*codec*" 2>/dev/null || true
find /var/tmp -maxdepth 3 -iname "*v4l2*" 2>/dev/null | head -n 20 || true
echo "=== Check V16 build status ==="
ps -o pid,stat,time,comm | grep -E "soong|siso|ninja|clang" || true
tail -n 10 /var/tmp/v16-jdsp-37487d7c/build.log
