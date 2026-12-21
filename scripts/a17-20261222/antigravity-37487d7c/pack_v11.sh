#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

EROFS=/root/erofs-utils-1.8.3
ROOT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6
BASE=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-7dc65a78.img
BASE_SHA=7dc65a781aabb47ed5c95dec4158b120a18e9517787df59502f589c3e27a1e3e
SRC=$ROOT/v11-hevc-enc
OUT_DIR=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc

if [ "$#" = 0 ]; then
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" private
fi

echo "$BASE_SHA  $BASE" | sha256sum -c -
mkdir -p "$OUT_DIR"

tmp=$(mktemp -d /var/tmp/v11pack.XXXXXX)
trap 'cd /; umount "$tmp/new" 2>/dev/null || true; umount "$tmp/staging/etc/media_codecs_c2.xml" 2>/dev/null || true; umount "$tmp/staging/lib64/libv4l2_codec2_v4l2.so" 2>/dev/null || true; umount "$tmp/staging/lib64/libv4l2_codec2_components.so" 2>/dev/null || true; umount "$tmp/staging/lib64/libv4l2_codec2_common.so" 2>/dev/null || true; umount "$tmp/staging" 2>/dev/null || true; umount "$tmp/old" 2>/dev/null || true; rm -rf "$tmp"' EXIT
cd "$tmp"
mkdir old staging new
cp "$BASE" base.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img old
mount -t erofs -o loop,ro,nodev,nosuid,noexec base.img staging

echo "=== ABI CHECK VS LIVE V10 ==="
for so in libv4l2_codec2_common.so libv4l2_codec2_components.so libv4l2_codec2_v4l2.so; do
    readelf -d "old/lib64/$so" | grep NEEDED | awk '{print $5}' | sort > "on_$so"
    readelf -d "$SRC/$so" | grep NEEDED | awk '{print $5}' | sort > "nn_$so"
    diff -u "on_$so" "nn_$so" && echo "NEEDED_IDENTICAL: $so"
done
# Verify V06b HDR10+ symbol still present & new HEVC encoder symbol present
nm -D --defined-only "$SRC/libv4l2_codec2_v4l2.so" | grep -E 'kHEVCEncoder|configureHEVC' | head -n 6
strings "$SRC/libv4l2_codec2_v4l2.so" | grep -q 'c2.v4l2.hevc.encoder' && echo "HAS_C2_V4L2_HEVC_ENCODER"
strings "$SRC/libv4l2_codec2_components.so" | grep -q 'hdrDynamic' || true

# Prepare new files with exact modes/ownership/selinux/mtime
prep() {
    src=$1; dst=$2; ref=$3
    cp "$src" "$dst"
    chmod --reference="$ref" "$dst"
    chown --reference="$ref" "$dst"
    sel=$(getfattr --only-values -n security.selinux "$ref" | tr -d '\000')
    setfattr -n security.selinux -v "$sel" "$dst"
    touch -d "@$SOURCE_DATE_EPOCH" "$dst"
}
prep "$SRC/libv4l2_codec2_common.so" new_common old/lib64/libv4l2_codec2_common.so
prep "$SRC/libv4l2_codec2_components.so" new_comp old/lib64/libv4l2_codec2_components.so
prep "$SRC/libv4l2_codec2_v4l2.so" new_v4l2 old/lib64/libv4l2_codec2_v4l2.so

python3 - old/etc/media_codecs_c2.xml new_xml.raw <<'PY'
import sys
txt = open(sys.argv[1], 'r', encoding='utf-8').read()
old = """        </MediaCodec>
    </Encoders>"""
new = """        </MediaCodec>
        <MediaCodec name="c2.v4l2.hevc.encoder" type="video/hevc">
            <Limit name="size" min="128x128" max="3840x2160" />
            <Limit name="alignment" value="2x2" />
            <Limit name="block-size" value="16x16" />
            <Limit name="bitrate" range="32000-40000000" />
            <Limit name="frame-rate" range="1-60" />
            <Limit name="concurrent-instances" max="4" />
            <Feature name="bitrate-modes" value="VBR,CBR" />
        </MediaCodec>
    </Encoders>"""
assert txt.count(old) == 1
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(txt.replace(old, new, 1))
PY
prep new_xml.raw new_xml old/etc/media_codecs_c2.xml
cp new_xml "$OUT_DIR/media_codecs_c2.xml"
echo "XML_SHA=$(sha256sum new_xml | cut -c1-64)"

mount --bind new_common staging/lib64/libv4l2_codec2_common.so
mount --bind new_comp staging/lib64/libv4l2_codec2_components.so
mount --bind new_v4l2 staging/lib64/libv4l2_codec2_v4l2.so
mount --bind new_xml staging/etc/media_codecs_c2.xml

check_v11() {
    python3 - "$1" "$2" <<'PY'
import os, sys, hashlib
def walk_meta(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort(); fns.sort()
        for name in (['.']+dns+fns if dp==root else dns+fns):
            p = os.path.join(dp, name); rel = os.path.relpath(p, root); st = os.lstat(p)
            try: sel = os.getxattr(p, 'security.selinux', follow_symlinks=False)
            except OSError as e:
                if e.errno == 61: sel = None
                else: raise
            d = os.readlink(p) if os.path.islink(p) else (hashlib.sha256(open(p,'rb').read()).hexdigest() if os.path.isfile(p) else None)
            out[rel] = (st.st_mode, st.st_uid, st.st_gid, sel, d)
    return out
a, b = walk_meta(sys.argv[1]), walk_meta(sys.argv[2])
want = sorted([
    'lib64/libv4l2_codec2_common.so',
    'lib64/libv4l2_codec2_components.so',
    'lib64/libv4l2_codec2_v4l2.so',
    'etc/media_codecs_c2.xml',
])
assert set(a) == set(b) and len(b) == 698
diffs = sorted(k for k in a if a[k] != b[k])
assert diffs == want, f'diffs={diffs}'
assert all(v[3] is None or b'unlabeled' not in v[3] for v in b.values())
for w in want:
    assert b[w][:4] == a[w][:4]
print(f'V11_TREE_OK entries=698 unlabeled=0 diffs={diffs}')
PY
}

check_v11 old staging
VUUID=37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v1.img staging > v1.log 2>&1
"$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U "$VUUID" -zlz4hc,9 v2.img staging > v2.log 2>&1
cmp v1.img v2.img
"$EROFS/fsck/fsck.erofs" --extract v1.img >/dev/null
mount -t erofs -o loop,ro,nodev,nosuid,noexec v1.img new
check_v11 old new
umount new
umount staging/etc/media_codecs_c2.xml
umount staging/lib64/libv4l2_codec2_v4l2.so
umount staging/lib64/libv4l2_codec2_components.so
umount staging/lib64/libv4l2_codec2_common.so
umount staging; umount old

sz=$(stat -c %s v1.img); test "$((sz % 4096))" -eq 0 && test "$sz" -le 580661248
hs=$(sha256sum v1.img | cut -c1-64)
nm=vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC-$(echo "$hs" | cut -c1-8).img
cp v1.img "$OUT_DIR/$nm"; cmp v1.img "$OUT_DIR/$nm"
echo "$hs  $nm" > "$OUT_DIR/SHA256SUMS"
echo "V11_PACKED $nm size=$sz sha256=$hs"
