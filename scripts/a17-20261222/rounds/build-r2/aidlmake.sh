#!/bin/sh
set -eu
export PATH=/bin:/usr/bin
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
cd /root/ug35-r2/aidl
srcs=$(sed -n '96,137p' Android.bp | sed -n 's/^[ ]*"\([a-z_0-9]*\.cpp\)",$/\1/p' | tr '\n' ' ')
echo "srcs=$srcs main.cpp aidl_language_l.cpp aidl_language_y.cpp ../base/file.cpp ../base/logging.cpp ../base/strings.cpp ../base/stringprintf.cpp ../base/threads.cpp ../base/errors_unix.cpp ../gtest/googletest/src/gtest-all.cc ../fmt/src/format.cc" > Host.mk
cat >> Host.mk <<'EOF'
CXXFLAGS=-std=gnu++23 -D_LARGEFILE64_SOURCE -DPLATFORM_SDK_VERSION=37 -I. -Iinclude -I../log/liblog/include -I../base/include -I../gtest/googletest/include -I../gtest/googletest -I../fmt/include -ffunction-sections -fdata-sections -O0 -g0
srcs+=../log/liblog/logger_write.cpp ../log/liblog/properties.cpp
objs=$(addsuffix .o,$(basename $(srcs)))
aidl-qpr2: $(objs)
	$(CXX) -pthread -Wl,--gc-sections -o $@ $^
EOF
echo START_AIDL
make -sj4 -k -f Host.mk CXX=/usr/lib/llvm21/bin/clang++ aidl-qpr2 > "$P/aidl-clang.log" 2>&1
echo OK
