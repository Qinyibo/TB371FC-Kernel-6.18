#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
VIMG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
P16=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/perf
modprobe erofs || true
TMP=$(mktemp -d /var/tmp/chk16.XXXXXX)
trap 'cd /; umount "$TMP/v" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/v"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$VIMG" "$TMP/v"
echo "=== 1. LIVE TB371FCFramework.apk CERT & PERMS ==="
ls -laZ "$TMP/v/overlay/TB371FCFramework.apk"
sha256sum "$TMP/v/overlay/TB371FCFramework.apk" "$P16/16-control-unsigned.apk" "$P16/16-candidate-unsigned.apk"
python3 - "$TMP/v/overlay/TB371FCFramework.apk" "$P16/16-candidate-unsigned.apk" <<'PY'
import sys, zipfile
for p in sys.argv[1:]:
    with zipfile.ZipFile(p) as z:
        print(p, [(i.filename, i.file_size, i.compress_type) for i in z.infolist()])
PY
# Copy out to inspect cert inside chroot if needed, or inspect META-INF/CERT
python3 - "$TMP/v/overlay/TB371FCFramework.apk" <<'PY'
import zipfile, hashlib, sys
with zipfile.ZipFile(sys.argv[1]) as z:
    for n in z.namelist():
        if 'META-INF' in n:
            print('META:', n, hashlib.sha256(z.read(n)).hexdigest()[:16])
PY
echo "=== 2. COMPARE SIGNING KEY WITH AOSP SECURITY KEYS ==="
ls -la "$W/build/make/target/product/security/"
echo "=== 3. CHECK device/lenovo/tb371fc/venus & v4l2_codec2 encoder ==="
ls -la "$W/device/lenovo/tb371fc/venus/"
grep -rn -i 'hevc\|265' "$W/device/lenovo/tb371fc/venus/" 2>/dev/null || true
grep -rn 'Encod.*Codec\|V4L2_PIX_FMT_H264\|V4L2_PIX_FMT_VP8\|V4L2_PIX_FMT_HEVC\|MEDIA_MIMETYPE_VIDEO_HEVC' "$W/external/v4l2_codec2/components/" "$W/external/v4l2_codec2/v4l2/V4L2Encode*" "$W/external/v4l2_codec2/common/" 2>/dev/null | head -n 30 || true
echo "=== 4. CHECK external/minigbm RGBA_1010102 / ABGR_2101010 ==="
grep -rn 'ABGR_2101010\|RGBA_1010102\|RGB10' "$W/external/minigbm/cros_gralloc/" "$W/external/minigbm/msm.c" 2>/dev/null | head -n 25 || true
echo "=== 5. CHECK MESA SOURCE LOCATION ==="
ls -la "$W/external/" | grep -i -E 'mesa|freedreno|turnip' || true
ls -la /var/tmp/role47-01a293b9/ /root/ 2>/dev/null | head -n 35
echo "=== 6. CHECK 16-candidate.xml & 16-control.xml ==="
cat "$P16/16-control.xml"; echo "---"; cat "$P16/16-candidate.xml"
echo "=== 7. CHECK HWUI libhwui.so BUILD TARGET IN NINJA ==="
grep -m 5 'libhwui\.so' "$W/out/soong/build.tb371fc.ninja" 2>/dev/null | head -n 5 || true
