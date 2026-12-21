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
C="$Q/configuration"
K=kquery.9HZaXx
T=$(mktemp -d "$N/build/rules.XXXXXX")
tag=${T##*/}
echo "BEGIN $tag"
test -f "$N/proc/version"
cp -r "$C/probe-inputs" "$T/input"
# Only run the same prebuilt native Kconfig parser. No make and no shared output.
sed '/^for i in live six android gki/,$d' "$K/run.sh" | grep -v '^/usr/lib/llvm21/bin/clang ' > "$T/run.sh"
cat >> "$T/run.sh" <<'END'
mkdir "$t/result"
export KCONFIG_WARN_UNKNOWN_SYMBOLS=1
for p in "$t"/input/control*.input "$t"/input/ack-gki.input "$t"/input/case-*.input "$t"/input/[A-Z]*.input; do
 k=${p##*/};k=${k%.input}
 d="$t/result/$k";mkdir "$d"
 cp "$p" "$d/.config"
 cd "$d"
 KCONFIG_CONFIG="$d/.config" "$o/conf" --olddefconfig "$src/Kconfig" > "$d/parse.log" 2>&1 || { tail -6 "$d/parse.log";exit 4; }
 case "$k" in
 control) cmp "$p" "$d/.config";;
 control-*) cmp "$d/.config" "$pfx/${k#control-}.config";;
 esac
 mv "$d/.config" "$d/config"
 echo "$k OK"
done
END
sed -i '/^mkdir "\$t\/result"/a pfx=/build/audit.PncZov/result' "$T/run.sh"
echo "$tag" > "$C/probepath"
rc=0
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh "/build/$tag/run.sh" "$tag" audit.PncZov > "$C/$tag.log" 2>&1 || rc=$?
tail -9 "$C/$tag.log"
mkdir -p "$C/$tag"
for f in "$T/result/"*;do if test -f "$f/config";then cp "$f/config" "$C/$tag/${f##*/}.config"; fi; if test -f "$f/parse.log";then cp "$f/parse.log" "$C/$tag/${f##*/}.log";fi;done
echo "EXIT=$rc" > "$C/$tag.exit"
exit $rc
