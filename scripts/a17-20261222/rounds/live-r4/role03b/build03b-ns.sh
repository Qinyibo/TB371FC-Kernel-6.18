#!/bin/sh
set -eu
umask 077
export LC_ALL=C PATH=/bin:/usr/bin:/sbin:/usr/sbin
: "${N:?}" "${A:?}" "${H:?}" "${T:?}" "${LOCKPID:?}"
test "$(readlink /proc/$LOCKPID/fd/9)" = "$N/build/.compile-lock"
if flock -n "$N/build/.compile-lock" true; then echo NO_OWNER; exit 21; fi
for i in /proc/[0-9]*/comm;do if read -r a < "$i" 2>/dev/null;then case "$a" in apk|make|clang*|ninja|soong_build|tar|zstd|cpio) echo BUSY;exit 15;;esac;fi;done
cd "$N/build"
sha256sum -c pre-attach/current.sha256
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers
835ece8aacf5a2f03c90a8597ae296ecf9b678ea78a657af8c2d1196cb1efd8b  out/arch/arm64/boot/Image.gz
33160a3bb85b259c604ba754c5c1f4b8eea8224376fd99110e699cff5a495d66  out/drivers/usb/typec/tcpm/tcpm.ko.staged' | sha256sum -c -
cmp "out/$T/tcpm.ko.staged" "$H1/tcpm.ko"
d=$(mktemp -d "$H/graph.XXXXXX")
mkdir "$d/upper" "$d/work" "$d/root"
m=$d/root
echo "GRAPH=$d"
mount -t overlay overlay -o "lowerdir=$N,upperdir=$d/upper,workdir=$d/work" "$m"
mount -t proc -o nosuid,nodev,noexec proc "$m/proc"
# Private mount/PID namespace lifetime is owned by the outer supervisor.
test "$$" -ne 0
test "$(readlink /proc/self/ns/mnt)" != "$PARENT_MNT"
(
cd "$m/build"
# Keep the original build path and reproduce its compiler and build metadata.
sed -n '1,/^}/p' attach.sh > role03.sh
cat >> role03.sh <<'DONE'
build drivers/usb/typec/tcpm/tcpm.o
build Image.gz modules
cd out
llvm-strip --strip-debug -o /build/check.ko drivers/usb/typec/tcpm/tcpm.ko
sha256sum arch/arm64/boot/Image.gz Module.symvers .config /build/check.ko
DONE
run03(){
  env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$m" /bin/sh /build/role03.sh
  for f in .config Module.symvers arch/arm64/boot/Image.gz; do cmp "out/$f" "$N/build/out/$f"; done
}
for f in "$A1"/000[12]-*.patch; do (cd src && patch --no-backup-if-mismatch -F0 -p1 < "$f"); done
cmp "src/$T/tcpm.c" "$H1/proof/$T/tcpm.c"
echo BASE_REBUILD
run03
cmp check.ko "$H/tcpm.ko"
echo EXACT_BASE_OK
for f in "$A"/0003-*.patch; do (cd src && patch --no-backup-if-mismatch -F0 -p1 < "$f"); done
cmp "src/$T/tcpm.c" "$H/proof/$T/tcpm.c"
echo CANDIDATE_BUILD
run03
if cmp -s check.ko "$H/tcpm.ko"; then exit 33; fi
cp check.ko "$d/new.ko"
cp "src/$T/tcpm.c" "$d/patched.c"
cp out/Module.symvers "$d/Module.symvers"
readelf -n "$d/new.ko" | grep 'Build ID'
sha256sum "$d/patched.c" "$d/new.ko"
cmp "$H/graph.Ley5WF/new.ko" "$d/new.ko"
sync -f "$m/build/check.ko"
echo CANDIDATE_OK
)
cd "$H"
cmp "$d/new.ko" "$H/graph.w8gkYv/new.ko"
echo GRAPH_COMPLETE
