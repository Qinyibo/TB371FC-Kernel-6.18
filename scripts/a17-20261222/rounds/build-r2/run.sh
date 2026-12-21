#!/bin/sh
set -eu
export PATH=/usr/bin:/bin:/sbin:/usr/sbin LC_ALL=C
umask 077
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
B=$(cat "$P/root.txt")
case "$B" in /root/ack-10a.??????) ;; *) exit 7;; esac
cd "$B"
for f in /proc/[0-9]*/comm; do
 if read -r c < "$f" 2>/dev/null; then case "$c" in apk|ninja|make|clang*|soong_build) echo BUSY; exit 21;; esac; fi
done
exec 9>build/.compile-lock
flock -n 9
tag=$(date -u +%Y%m%d-%H%M%S)
dest="$P/build-$tag"
test ! -e "$dest.log"
cp "$P/compile.sh" build/compile.sh
mount -t proc -o nosuid,nodev,noexec proc "$B/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$B/proc" || rc=99
 echo "BUILD_EXIT=$rc" | tee "$dest.exit"
 tail -10 "$dest.log"
 exit "$rc"
}
trap cleanup EXIT
echo "KBUILD $tag"
env -i HOME=/root PATH=/usr/bin:/bin:/usr/sbin:/sbin chroot "$B" /bin/sh /build/compile.sh > "$dest.log" 2>&1
