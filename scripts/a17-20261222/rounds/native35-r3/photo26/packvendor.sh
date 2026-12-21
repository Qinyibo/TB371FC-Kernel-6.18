#!/bin/sh
set -eu
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C
R=/mnt/e/TB371FC-Repair-1219
P=$R/build-01a291a2-r2
Q=$R/native35-01a291a2-r3
N=/root/ack-net.A9YKhA
B=/root/ack-10a.KE7rGK
U=$R/TB371FC-Kernel-Evolution/aosp17/kernel/unified
cd "$N/build"
set -o pipefail
umask 077
export SOURCE_DATE_EPOCH=1796963693
C="$Q/photo26"
f="$Q/cam26/vendor-CAM26-95b8b7ed.img"
E=/root/erofs-utils-1.8.3
if [ "$#" -eq 0 ];then
 modprobe erofs
 exec unshare -m /bin/sh "$C/packvendor.sh" local
fi
test "$1" = local
mount --make-rprivate /
G=$(mktemp -d /root/torch26.XXXXXX)
echo "$G" > "$C/pack-root"
echo "BEGIN $G"
cd "$G"
mkdir old new repl
svc=bin/hw/android.hardware.camera.provider-service.tb371fc
ue=etc/ueventd.rc
pol=etc/selinux/vendor_sepolicy.cil
echo "95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76  $f" | sha256sum -c -
test "$(stat -c %s "$f")" = 110542848
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$f" old
echo "f7bb3ce730693a2d6cfe6077b513b21189a381f8c312c7bf3966dcf82cde80be  old/$svc" |sha256sum -c -
echo "17e49bc48a9c4425fc7d3b3e9cf4908f7a3c36f307b96cd4096e521c1b47d8b2  old/$pol" |sha256sum -c -
echo "66f16a8107b7a6d7bfad7bf0f761934babd6ef19ff98b0b741aafc4a26e4da2a  old/$ue" |sha256sum -c -
echo "ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4  $C/provider.bin" |sha256sum -c -
pack(){
 "$E/mkfs/mkfs.erofs" -T 1796963693 -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 "$1.img" old > "$1.log" 2>&1
 sha256sum "$1.img"
}
pack empty
cmp "$f" empty.img
for p in "$svc"; do
 mkdir -p "repl/$(dirname "$p")"
 cp -a "old/$p" "repl/$p"
done
cat "$C/provider.bin" > "repl/$svc"
sha256sum "repl/$svc" | tee "$C/vendor-files.sha"
for p in "$svc";do touch -r "old/$p" "repl/$p"; mount --bind "repl/$p" "old/$p";done
pack a
pack b
for p in "$svc"; do umount "old/$p";done
cmp a.img b.img
"$E/fsck/fsck.erofs" --extract a.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec a.img new
python3 -B "$P/vendor-tree.py" old new "$svc" |tee "$C/vendor-tree.log"
cmp new/etc/fstab.tb371fc old/etc/fstab.tb371fc
cmp new/etc/init/android.hardware.camera.provider-service.tb371fc.rc old/etc/init/android.hardware.camera.provider-service.tb371fc.rc
for p in "$svc";do cmp "new/$p" "repl/$p";done
umount new
umount old
size=$(stat -c %s a.img)
test "$size" -le 580661248
test "$((size % 4096))" -eq 0
sha=$(sha256sum a.img|cut -d' ' -f1)
target=$C/vendor-PHOTO25-$(echo "$sha" |cut -c1-8).img
if test -e "$target";then cmp a.img "$target";else cp a.img "$target";fi
cmp a.img "$target"
echo "$size $sha" > "$C/image.sha"
echo "PASS empty, twice, inventory, metadata, fsck. Vendor $size $sha"
