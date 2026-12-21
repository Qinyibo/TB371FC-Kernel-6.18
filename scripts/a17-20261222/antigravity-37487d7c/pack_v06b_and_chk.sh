#!/bin/sh
set -eu
SO2=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/v06b/libv4l2_codec2_v4l2.so
echo "=== v4l2.so NEEDED ==="
readelf -d "$SO2" | grep NEEDED
echo "=== v4l2.so LOAD align ==="
readelf -l "$SO2" | grep -A1 LOAD
echo "=== pack_v06b ==="
tr -d '\r' < <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/pack_v06b.sh > /tmp/pack_v06b.sh
chmod +x /tmp/pack_v06b.sh
/bin/sh /tmp/pack_v06b.sh
echo "=== check audio APEX payload & tools ==="
python3 - <<'PY'
import zipfile
z = zipfile.ZipFile('<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/live_audio_apex/com.android.hardware.audio.apex')
d = z.read('apex_payload.img')
print('payload_len=', len(d), 'erofs_magic=', d[1024:1028].hex(), 'ext4_magic=', d[1080:1082].hex())
PY
ls -l /sbin/mke2fs /sbin/debugfs /sbin/e2fsck /usr/sbin/debugfs /var/tmp/role47-01a293b9/ubuntu/usr/sbin/mke2fs /var/tmp/role47-01a293b9/ubuntu/sbin/debugfs 2>/dev/null || true
grep -E '^(apexer|deapexer|avbtool|e2fsdroid|mke2fs_static|debugfs_static|signapk|mkfs\.erofs)$' /var/tmp/role47-01a293b9/ubuntu/work/out/target/product/tb371fc/all_modules.txt || true
