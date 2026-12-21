#!/bin/sh
set -u
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. failed to retrieve presentation position ==="
grep -rn -C 15 "failed to retrieve presentation position" "$W/hardware/interfaces/audio/aidl/default/" | head -n 45
echo "=== 2. C2PlatformSupport BASIC_LINEAR / DEFAULT_LINEAR ==="
grep -rn "DEFAULT_LINEAR\|DMABUF\|ION" "$W/frameworks/av/media/codec2/vndk/" | head -n 35
echo "=== 3. Verify V16 audio.apex jarsigner with LD_LIBRARY_PATH ==="
modprobe erofs
mkdir -p /tmp/av16b /var/tmp/role47-01a293b9/ubuntu/tmp/av16_chk2
mount -t erofs -o loop,ro /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/v16/vendor-V16-AUDFIX-HWC04-JDSP-35af78e1.img /tmp/av16b
cp /tmp/av16b/apex/com.android.hardware.audio.apex /var/tmp/role47-01a293b9/ubuntu/tmp/av16_chk2/audio.apex
umount /tmp/av16b; rmdir /tmp/av16b
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -c '
  LD_LIBRARY_PATH=/work/prebuilts/jdk/jdk21/linux-x86/lib:/work/prebuilts/jdk/jdk21/linux-x86/lib/jli \
  /work/prebuilts/jdk/jdk21/linux-x86/bin/jarsigner -verify /tmp/av16_chk2/audio.apex 2>&1 | tail -n 10
'
rm -rf /var/tmp/role47-01a293b9/ubuntu/tmp/av16_chk2
