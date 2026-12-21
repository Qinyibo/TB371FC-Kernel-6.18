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
exec 9>.compile-lock
flock -n 9
C="$Q/configuration"
A=audit.PncZov
test -d "$A/live.o/scripts/kconfig"
t=$(mktemp -d "$N/build/kquery.XXXXXX")
echo "BEGIN ${t##*/}"
cp "$C/kquery.c" "$t/"
sed -n '1,12p' network.sh > "$t/run.sh"
cat >> "$t/run.sh" <<'END'
t=/build/$1
p=/build/$2
o=$p/live.o/scripts/kconfig
src=/build/src
/usr/lib/llvm21/bin/clang -std=gnu17 -I"$src/scripts/kconfig" -I"$src/scripts/include" -I"$o" "$t/kquery.c" "$o"/confdata.o "$o"/expr.o "$o"/lexer.lex.o "$o"/menu.o "$o"/parser.tab.o "$o"/preprocess.o "$o"/symbol.o "$o"/util.o -o "$t/kquery"
export CLANG_FLAGS="--target=aarch64-linux-gnu -fintegrated-as -Werror=unknown-warning-option -Werror=ignored-optimization-argument -Werror=option-ignored -Werror=unused-command-line-argument"
export srctree=$src SRCARCH=arm64 CC=clang LD=ld.lld AS=llvm-as AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump READELF=llvm-readelf STRIP=llvm-strip LLVM_IAS=1 CROSS_COMPILE="" KERNELVERSION=6.18.65
export HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld PAHOLE=pahole RUSTC=rustc BINDGEN=bindgen RUSTFMT=rustfmt
export CC_VERSION_TEXT="$(clang --version | sed -n '1p')" PAHOLE_VERSION="$(/build/src/scripts/pahole-version.sh pahole)"
export CC_COMPAT="clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" KCFLAGS="-Werror -fdebug-prefix-map=/build/=/tb371fc/"
cd "$t"
for i in live six android gki live_board_a16;do
 KCONFIG_CONFIG="$p/result/$i.config" "$t/kquery" "$src/Kconfig" "$p/result/$i.config" "$t/$i.rebuilt" > "$t/$i.tsv"
 if ! cmp -s "$p/result/$i.config" "$t/$i.rebuilt"; then
  diff -u "$p/result/$i.config" "$t/$i.rebuilt" | head -55 || :
  exit 7
 fi
 echo "$i verified identical";wc -l "$t/$i.tsv"
done
END
tag=${t##*/}
echo "$tag" > "$C/querypath"
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$N/proc" || rc=99
 if [ "$rc" = 0 ]; then mkdir "$C/$tag"; cp "$t"/*.tsv "$C/$tag/";fi
 echo "EXIT=$rc" | tee "$C/$tag.exit"
 tail -22 "$C/$tag.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh "/build/$tag/run.sh" "$tag" "$A" > "$C/$tag.log" 2>&1
