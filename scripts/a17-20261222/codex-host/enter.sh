#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
: "${U:?}" "${L:?}" "${I:?}" "${E:?}" "${H:?}" "${W:?}"
p=$(cat "$H/owner.pid")
test "$(readlink /proc/$p/fd/8)" = "$U/.build-lock"
test "$(readlink /proc/$p/fd/9)" = "$U/graph.lock"
if flock -n "$U/.build-lock" true || flock -n "$U/graph.lock" true;then exit 42;fi
exec 7<"$H";flock -n 7||exit 43
for f in /proc/[0-9]*/comm;do
 if read -r c < "$f";then case "$c" in ninja|make|clang*|soong_build|chroot|ld.lld|git|unshare|java|javac|kotlinc|nsjail)echo "busy $c";exit 44;;esac;fi
done
case "$1" in *[!A-Za-z0-9_-]*|"") exit 45;;esac
tag=$1;shift
test ! -e "$H/$tag.log"
test -f "$W/inside.sh"
export PARENT="$(readlink /proc/self/ns/mnt)"
rc=0
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
    test "$(readlink /proc/self/ns/mnt)" != "$PARENT"
    test "$$" -eq 1
    test ! -L "$L/mnt"
    test -z "$(ls -A "$L/mnt")"
    mount --bind "$L" "$L"
    mount --bind "$I" "$L/input"
    mount -o remount,bind,ro,nosuid,nodev,noexec "$L/input"
    mount -t proc -o nosuid,nodev,noexec proc "$L/proc"
    exec < "$W/inside.sh"
    cd "$L"
    pivot_root . mnt
    cd /
    /bin/umount -l /mnt
    test -z "$(ls -A /mnt)"
    test -d /work/build/soong
    exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=<WSL_USER_HOME> LANG=C.UTF-8 LC_ALL=C.UTF-8 USER=ui47 LOGNAME=ui47 \
      /usr/sbin/chroot --userspec=1000:1000 --groups=1000 / /usr/bin/setpriv --no-new-privs /bin/bash -s -- "$@" 7<&-
' worker "$@" > "$H/$tag.log" 2>&1 || rc=$?
test -z "$(grep -Fl "$L/input" /proc/[0-9]*/mountinfo 2>/dev/null || true)" || exit 47
printf 'rc=%s\n' "$rc" > "$H/$tag.exit"
tail -16 "$H/$tag.log"|cut -c1-205
printf 'TASK_RC=%s\n' "$rc"
exit "$rc"
