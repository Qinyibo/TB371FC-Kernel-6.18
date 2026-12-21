#!/bin/sh
set -u
WORK=/var/tmp/role47-01a293b9/ubuntu
umount /tmp/av16 2>/dev/null || true
rmdir /tmp/av16 2>/dev/null || true
echo "=== 1. Check apex zip signature ==="
if [ -f "$WORK/tmp/av16_chk/audio.apex" ]; then
    chroot "$WORK" /bin/sh -c '
      APKS=$(ls /work/prebuilts/sdk/tools/lib/apksigner.jar /work/out/host/linux-x86/framework/apksigner.jar 2>/dev/null | head -n 1 || true)
      JAVA=/work/prebuilts/jdk/jdk21/linux-x86/bin/java
      test -x "$JAVA" || JAVA=$(which java)
      if [ -n "$APKS" ]; then
        "$JAVA" -jar "$APKS" verify --verbose --print-certs /tmp/av16_chk/audio.apex 2>&1 || true
      else
        /work/prebuilts/jdk/jdk21/linux-x86/bin/jarsigner -verify /tmp/av16_chk/audio.apex 2>&1 | tail -n 10 || true
      fi
    '
    rm -rf "$WORK/tmp/av16_chk"
fi
echo "=== 2. Check BASIC_LINEAR allocator ==="
grep -n -C 8 "BASIC_LINEAR\|DEFAULT_LINEAR" "$WORK/work/frameworks/av/media/codec2/vndk/C2PlatformSupport.cpp" | head -n 35
echo "=== 3. Check AHAL_StreamAlsaBase refinePosition ==="
grep -rn -C 12 "refinePosition" "$WORK/work/hardware/interfaces/audio/aidl/default/" | head -n 55
echo "=== 4. Check C2PlatformSupport DMABUF/ION ==="
grep -n -C 5 "CreateAllocator" "$WORK/work/frameworks/av/media/codec2/vndk/C2PlatformSupport.cpp" | head -n 25
