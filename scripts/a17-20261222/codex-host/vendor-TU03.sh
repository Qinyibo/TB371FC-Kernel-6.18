#!/bin/sh
# Build an offline EROFS candidate. No device connection.
set -eu
set -o pipefail
umask 077
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
: "${PHOTO:?}" "${DRIVER:?}" "${DEST:?}" "${TREE_CHECK:?}" "${EROFS:?}"
if [ "$#" = 0 ];then
   modprobe erofs
   exec unshare -m --net --propagation private /bin/sh "$0" private
fi
test "$1" = private
test -z "$(find "$DEST" -maxdepth 1 -name 'vendor-TU03-*.img' -print -quit 2>/dev/null)"
test -f "$PHOTO" && test -f "$DRIVER" && test -f "$TREE_CHECK"
echo "af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515  $PHOTO
b0cef8e80bba23e2bd97fe2d91c8acda34384876836bfea252c1c7ffbdf6d656  $DRIVER" | sha256sum -c -
test "$(stat -c %s "$PHOTO")" -eq 110546944
mkdir -p "$DEST"
tmp=$(mktemp -d /var/tmp/tu02-vendor.XXXXXX)
cd "$tmp"
echo "Offline scratch $tmp"
mkdir old staging new
cp "$PHOTO" photo.img
cmp "$PHOTO" photo.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec photo.img old
lib=lib64/hw/vulkan.freedreno.so
echo "6d0f659073ab85599a95b020cb4e1a49d889373ce348f2bd40485fe2b57cb850  old/$lib" |sha256sum -c -
pack(){
    "$EROFS/mkfs/mkfs.erofs" -T "$SOURCE_DATE_EPOCH" -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 "$1.img" staging > "$1.log" 2>&1
    sha256sum "$1.img"
}
mount -t erofs -o loop,ro,nodev,nosuid,noexec photo.img staging
pack control
cmp control.img photo.img
echo PHOTO25_ROUNDTRIP_EXACT
cp -a "old/$lib" driver
cat "$DRIVER" > driver
touch -r "old/$lib" driver
mount --bind driver "staging/$lib"
python3 -B "$TREE_CHECK" old staging "$lib"
pack candidate
pack repeat
umount "staging/$lib"
umount staging
cmp candidate.img repeat.img
"$EROFS/fsck/fsck.erofs" --extract candidate.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec candidate.img new
python3 -B "$TREE_CHECK" old new "$lib" |tee "$DEST/vendor-tree.log"
cmp "new/$lib" "$DRIVER"
getfattr --only-values -n security.selinux "new/$lib" | tr -d '\000'
echo
cmp old/etc/fstab.tb371fc new/etc/fstab.tb371fc
cmp old/bin/hw/android.hardware.camera.provider-service.tb371fc new/bin/hw/android.hardware.camera.provider-service.tb371fc
cmp old/bin/hw/android.hardware.composer.hwc3-service.drm new/bin/hw/android.hardware.composer.hwc3-service.drm
cmp old/etc/selinux/vendor_sepolicy.cil new/etc/selinux/vendor_sepolicy.cil
umount new
umount old
size=$(stat -c %s candidate.img)
test "$size" -le 580661248
test "$((size % 4096))" -eq 0
h=$(sha256sum candidate.img |cut -c1-64)
name=vendor-TU03-$(echo "$h" |cut -c1-8).img
cp candidate.img "$DEST/$name"
cmp candidate.img "$DEST/$name"
echo "$h  $name" > "$DEST/SHA256SUMS"
echo "VERIFIED size=$size hash=$h"
