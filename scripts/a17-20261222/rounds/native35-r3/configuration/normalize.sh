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
for i in /proc/[0-9]*/comm; do
 if read -r a < "$i" 2>/dev/null; then case "$a" in apk|make|clang*|ninja|soong_build) echo BUSY;exit 15;; esac;fi
done
exec 9>.compile-lock
flock -n 9
C=$Q/configuration
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config' | sha256sum -c -
cmp out/.config "$C/installed.config"
work=$(mktemp -d /root/ack-net.A9YKhA/build/audit.XXXXXX)
echo "BEGIN ${work##*/}"
echo "$work" > "$C/runpath"
tag=${work##*/}
cp "$C"/installed.config "$work/live"
cp "$C"/tb371fc_6.18_defconfig "$work/six"
cp "$C"/tb371fc_android_defconfig "$work/android"
cp "$C"/tb371fc_gki_defconfig "$work/gki"
cp "$C"/tb371fc_GKI.config "$work/board"
cp "$C"/tb371fc_android16.config "$work/a16"
python3 -B - "$C" "$work" <<'PY'
import sys,hashlib,json,re
from pathlib import Path
p=Path(sys.argv[1]);d=Path(sys.argv[2])
for path,_,size,h in json.loads((p/'verified.json').read_text())['files']:
 b=(p/Path(path).name).read_bytes()
 assert len(b)==size and hashlib.sha256(b).hexdigest()==h
 for line in b.decode().splitlines():
  if line and not line.startswith('#'):
   assert re.fullmatch(r'CONFIG_[A-Za-z0-9_]+=(?:[A-Za-z0-9_+.,/:-]+|"[^"`$\n]*")',line),line.split('=')[0]
PY
sed -n '1,12p' network.sh > "$work/do.sh"
cat >> "$work/do.sh" <<'END'
AUD=/build/$1
cd "$AUD"
mkdir result
for item in live six android gki live_board live_a16 live_board_a16 six_board_a16 android_board_a16 gki_board_a16 gki_board; do
 mkdir "$item.o"
 out="$AUD/$item.o"
 base="${item%%_*}"
 case "$item" in
  *_board_a16) bash /build/src/scripts/kconfig/merge_config.sh -m -O "$out" "$AUD/$base" "$AUD/board" "$AUD/a16" > "result/$item.merge";;
  *_board) bash /build/src/scripts/kconfig/merge_config.sh -m -O "$out" "$AUD/$base" "$AUD/board" > "result/$item.merge";;
  *_a16) bash /build/src/scripts/kconfig/merge_config.sh -m -O "$out" "$AUD/$base" "$AUD/a16" > "result/$item.merge";;
  *) cp "$AUD/$base" "$out/.config";;
 esac
 cp "$out/.config" "result/$item.request"
 make -C /build/src -j12 O="$out" ARCH=arm64 LLVM=1 HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld "KCFLAGS=-Werror -fdebug-prefix-map=/build/=/tb371fc/" "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" "PAHOLE_FLAGS=--btf_gen_floats -j1" olddefconfig > "result/$item.log" 2>&1 || { tail -12 "result/$item.log";exit 9; }
 cp "$out/.config" "result/$item.config"
 sha256sum "result/$item.config"
 if [ "$item" = live ]; then cmp live "$out/.config"; fi
done
END
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$N/proc" || rc=99
 if test -d "$work/result"; then mkdir -p "$C/$tag"; cp -r "$work/result/." "$C/$tag/";fi
 cmp "$C/installed.config" out/.config || rc=98
 echo "EXIT=$rc" | tee "$C/$tag.exit"
 tail -12 "$C/$tag.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh "/build/$tag/do.sh" "$tag" > "$C/$tag.log" 2>&1
