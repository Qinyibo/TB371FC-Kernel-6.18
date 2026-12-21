#!/bin/sh
set -eu
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/st2094_40_dev
CXX=$(which g++ 2>/dev/null || which clang++ 2>/dev/null || ls /var/tmp/role47-01a293b9/ubuntu/work/prebuilts/clang/host/linux-x86/clang-r*/bin/clang++ 2>/dev/null | sort | tail -n 1 || true)
echo "CXX=$CXX"
tr -d '\r' < "$S/st2094_40.h" > /tmp/st2094_40.h
tr -d '\r' < "$S/host_test.cpp" > /tmp/host_test.cpp
"$CXX" -std=c++20 -O2 -Wall -Wextra -Werror -I/tmp -o /tmp/st2094_40_host_test /tmp/host_test.cpp
/tmp/st2094_40_host_test
rm -f /tmp/st2094_40.h /tmp/host_test.cpp /tmp/st2094_40_host_test
echo "=== V08 BUILD TAIL ==="
tail -n 20 /var/tmp/v08-jdsp-37487d7c/build.log || true
