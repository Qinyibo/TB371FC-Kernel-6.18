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
C="$Q/cam26"
f="$P/images/vendor-ug35.img"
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
echo "ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5  $f" | sha256sum -c -
test "$(stat -c %s "$f")" = 110538752
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$f" old
echo "0864845154b796e6375289798dfdddb73c54f70e649facf00e4fb8302d7a3686  old/$svc" |sha256sum -c -
echo "8a72c258d300786a032ccca1c27c9a5c22eb871510552c211225ac05b834211c  old/$pol" |sha256sum -c -
echo "13d2425dfd76e871639eff301ad87a0e9294cceceeb178b4dd30c68da8521088  old/$ue" |sha256sum -c -
echo "f7bb3ce730693a2d6cfe6077b513b21189a381f8c312c7bf3966dcf82cde80be  $C/provider.bin" |sha256sum -c -
pack(){
 "$E/mkfs/mkfs.erofs" -T 1796963693 -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 "$1.img" old > "$1.log" 2>&1
 sha256sum "$1.img"
}
pack empty
cmp "$f" empty.img
for p in "$svc" "$ue" "$pol"; do
 mkdir -p "repl/$(dirname "$p")"
 cp -a "old/$p" "repl/$p"
done
cat "$C/provider.bin" > "repl/$svc"
printf '\n' >> "repl/$ue"
cat "$C/ueventd.add" >> "repl/$ue"
printf '\n' >> "repl/$pol"
cat "$C/torch.cil" >> "repl/$pol"
printf '\n' >> "repl/$pol"
echo "17e49bc48a9c4425fc7d3b3e9cf4908f7a3c36f307b96cd4096e521c1b47d8b2  repl/$pol" |sha256sum -c -
sha256sum "repl/$svc" "repl/$ue" "repl/$pol" |tee "$C/vendor-files.sha"
for p in "$svc" "$ue" "$pol";do touch -r "old/$p" "repl/$p"; mount --bind "repl/$p" "old/$p";done
pack a
pack b
for p in "$svc" "$ue" "$pol"; do umount "old/$p";done
cmp a.img b.img
"$E/fsck/fsck.erofs" --extract a.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec a.img new
python3 -B "$P/vendor-tree.py" old new "$svc" "$ue" "$pol" |tee "$C/vendor-tree.log"
cmp new/etc/fstab.tb371fc old/etc/fstab.tb371fc
cmp new/etc/init/android.hardware.camera.provider-service.tb371fc.rc old/etc/init/android.hardware.camera.provider-service.tb371fc.rc
for p in "$svc" "$ue" "$pol";do cmp "new/$p" "repl/$p";done
umount new
umount old
size=$(stat -c %s a.img)
test "$size" -le 580661248
test "$((size % 4096))" -eq 0
sha=$(sha256sum a.img|cut -d' ' -f1)
target=$C/vendor-CAM26-$(echo "$sha" |cut -c1-8).img
if test -e "$target";then cmp a.img "$target";else cp a.img "$target";fi
cmp a.img "$target"
echo "$size $sha" > "$C/image.sha"
echo "PASS empty, twice, inventory, metadata, fsck. Vendor $size $sha"
