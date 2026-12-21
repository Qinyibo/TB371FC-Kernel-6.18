#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
IMG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01/vendor-TU03-HWC02-DC-AUD01-9a745932.img
DST=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/live_audio_apex
mkdir -p "$DST"
if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi
tmp=$(mktemp -d /var/tmp/apexchk.XXXXXX)
trap 'cd /; umount "$tmp/v" 2>/dev/null || true; rm -rf "$tmp"' EXIT
mkdir "$tmp/v"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$IMG" "$tmp/v"
cp "$tmp/v/apex/com.android.hardware.audio.apex" "$DST/com.android.hardware.audio.apex"
ls -la "$DST/com.android.hardware.audio.apex"
sha256sum "$DST/com.android.hardware.audio.apex"
python3 - "$DST/com.android.hardware.audio.apex" "$W/hardware/interfaces/apexkey/com.android.hardware.avbpubkey" <<'PY'
import sys, zipfile, hashlib
z = zipfile.ZipFile(sys.argv[1])
print('ZIP_MEMBERS:', [(i.filename, i.file_size, i.compress_type) for i in z.infolist()])
pk = z.read('apex_pubkey')
aosp = open(sys.argv[2], 'rb').read()
print('PUBKEY_MATCH_AOSP:', pk == aosp, 'len_apex=', len(pk), 'len_aosp=', len(aosp))
print('PUBKEY_SHA_APEX:', hashlib.sha256(pk).hexdigest())
print('PUBKEY_SHA_AOSP:', hashlib.sha256(aosp).hexdigest())
if 'apex_manifest.pb' in z.namelist():
    print('MANIFEST_PB_HEX:', z.read('apex_manifest.pb').hex())
PY
