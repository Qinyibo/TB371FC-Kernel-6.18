#!/bin/sh
set -eu
set -o pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
umask 077
base=/mnt/e/TB371FC-Repair-1219
repo=$base/review-01a28ecc
test -d "$repo"
for f in /proc/[0-9]*/comm; do
 if read -r pn < "$f" 2>/dev/null; then
  case "$pn" in apk|make|ninja|clang|clang-21|clang-22|soong_build) echo "BUSY $pn";exit 3;; esac
 fi
done
for tool in mount umount tar gzip sha256sum chroot mknod; do command -v "$tool"; done
test "$(df -Pk /root | tail -1 | awk '{print $4}')" -gt 4200000 || { echo 'Need 4.2 GB free on E Rescue';exit 4; }
job=$(mktemp -d /root/usb22.XXXXXX)
echo "JOB=$job"
cd "$job"
j="$job/root"
mkdir -p "$j/build" "$j/dev" "$j/tmp" "$j/proc" "$j/root" "$j/etc" "$j/usr"
cleanup(){
 rc=$?
 trap - EXIT
 if test "$proc" = 1;then umount "$j/proc" || rc=90;fi
 echo "BUILD_EXIT=$rc"
 exit "$rc"
}
proc=0
trap cleanup EXIT
echo 'STAGE inputs'
cp "$repo/r596125-kbuild.tar" compiler.tar
cp "$repo/usb22-inputs.tgz" inputs.tgz
echo '3b0bc0943eed2074a66c5e2f23f2ca1311f0130279ac26cc763738fc0be68876  compiler.tar' | sha256sum -c -
echo 'f25f10903df6bde410f9857280bdef72527a38deae84262ccd3cce53f2464e33  inputs.tgz' | sha256sum -c -
cp "$base/round1/ack-61865.tar.gz" source.tgz
echo '7dc06cfc05654c57f1ad02494ca8403d29a052c7fe689dfbef88fce2f1dbc366  source.tgz' | sha256sum -c -
echo 'STAGE private tools'
cp -a /bin /sbin /lib "$j/"
for part in bin sbin include lib share libexec;do if test -d "/usr/$part";then cp -a "/usr/$part" "$j/usr/";fi;done
test -d "$j/lib" && test ! -L "$j/lib"
test -x "$j/bin/sh"
mkdir "$j/lib64" "$j/lib/x86_64-linux-gnu"
tar -C "$j" -xf compiler.tar
tar -C "$j" -xzf inputs.tgz
(cd "$j/clang-r596125" && sha256sum -c SHA256SUMS > "$job/compiler-verify.log")
echo 'STAGE private ACK'
tar -C "$j/build" -xzf source.tgz
mv "$j/build/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a" "$j/build/src"
(cd "$j/build/src" && sha256sum -c ../base.sha256)
for pair in 'null 3' 'zero 5' 'random 8' 'urandom 9';do
 set -- $pair
 mknod "$j/dev/$1" c 1 "$2"
done
ln -s /proc/self/fd "$j/dev/fd"
ln -s /proc/self/fd/0 "$j/dev/stdin"
ln -s /proc/self/fd/1 "$j/dev/stdout"
ln -s /proc/self/fd/2 "$j/dev/stderr"
mount -t proc -o nosuid,nodev,noexec proc "$j/proc"
proc=1
env -i PATH=/bin:/usr/bin:/sbin:/usr/sbin HOME=/root LC_ALL=C chroot "$j" /bin/sh /build/inside.sh
dest="$repo/objects-$(basename "$job").tar"
test ! -e "$dest"
tar -C "$j/build" -cf "$dest" board.o p0010.o joined.o board.imports p0010.imports joined.imports out/.config compiler.txt
sha256sum "$dest"
