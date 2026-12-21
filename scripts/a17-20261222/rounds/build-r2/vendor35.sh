#!/bin/sh
set -eu
set -o pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
V=/mnt/e/TB371FC-Repair-1219/review-01a291a2
G=/root/ug35-r2
E=/root/erofs-utils-1.8.3
cd "$G"
if [ "$#" -eq 0 ]; then
 modprobe erofs
 exec unshare -m /bin/sh "$P/vendor35.sh" local
fi
test "$1" = local
mount --make-rprivate /
svc=bin/hw/android.hardware.usb.gadget-service.tb371fc
rc=etc/init/init.tb371fc.gadget.rc
pol=etc/selinux/vendor_sepolicy.cil
echo 'ab5ab0c527552939f5d7fb468c6e30685f53ce3672b3dd4caaf03832c1526066  fs48.img' | sha256sum -c -
cmp fs48.img empty.img
mount -t erofs -o loop,ro,nodev,nosuid,noexec fs48.img old
work=$(mktemp -d "$G/run.XXXXXX")
echo "$work"
mkdir "$work/repl" "$work/new"
for f in "$svc" "$rc" "$pol"; do
 mkdir -p "$work/repl/$(dirname "$f")"
 cp -a "old/$f" "$work/repl/$f"
done
cat "$P/UG35-final" > "$work/repl/$svc"
cat "$V/host35/src/rootdir/init.tb371fc.gadget.rc" > "$work/repl/$rc"
printf '\n' >> "$work/repl/$pol"
cat "$P/gadget.cil" >> "$work/repl/$pol"
printf '\n' >> "$work/repl/$pol"
echo "8a72c258d300786a032ccca1c27c9a5c22eb871510552c211225ac05b834211c  $work/repl/$pol" | sha256sum -c -
echo "fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79  $work/repl/$svc" | sha256sum -c -
for f in "$svc" "$rc" "$pol"; do
 touch -r "old/$f" "$work/repl/$f"
 mount --bind "$work/repl/$f" "old/$f"
done
for build in a b; do
 "$E/mkfs/mkfs.erofs" -T 1796963693 -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -zlz4hc,9 "$work/$build.img" old > "$work/$build.log" 2>&1
 sha256sum "$work/$build.img"
done
for f in "$svc" "$rc" "$pol"; do umount "old/$f"; done
cmp "$work/a.img" "$work/b.img"
test "$(stat -c %s "$work/a.img")" -le 580661248
"$E/fsck/fsck.erofs" --extract "$work/a.img"
mount -t erofs -o loop,ro,nodev,nosuid,noexec "$work/a.img" "$work/new"
python3 -B "$P/vendor-tree.py" old "$work/new" "$svc" "$rc" "$pol"
cmp "$work/new/etc/fstab.tb371fc" old/etc/fstab.tb371fc
stat -c %s "$work/a.img"
umount "$work/new"
umount old
test ! -e "$P/images/vendor-ug35.img"
cp "$work/a.img" "$P/images/vendor-ug35.img"
cmp "$work/a.img" "$P/images/vendor-ug35.img"
echo 'PASS UG35'
