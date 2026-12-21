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
C="$Q/configuration"
A=audit.PncZov
cmp out/.config "$C/installed.config"
sha256sum -c pre-attach/current.sha256 >/dev/null
test "$(df -Pk /root | tail -1 | awk '{print $4}')" -gt 41000000
test ! -e "$A/reference"
for i in six gki android; do cmp "$A/result/$i.config" "$C/$A/$i.config"; done
echo "BEGIN Reproduce public configs $(date -u +%FT%TZ)"
cp -a src "$A/reference"
fw="$N/var/tmp/tb371fc-sync-full-build/fw-embedded"
dst="$N/build/$A/reference/firmware/tb371fc"
test ! -e "$dst"
mkdir -p "$dst"
(cd "$fw" && sha256sum -c "$U/../config-audit/firmware.sha256")
cp -a "$fw/." "$dst/"
(cd "$dst" && sha256sum -c "$U/../config-audit/firmware.sha256" > "$C/firmware.log")
sed -n '1,12p' network.sh > "$A/run-variant.sh"
cat >> "$A/run-variant.sh" <<'END'
i=$1
A=/build/audit.PncZov
out=$A/build-$i
src=$A/reference
test ! -e "$out"
mkdir "$out"
cp "$A/result/$i.config" "$out/.config"
build_one(){
 make -C "$src" -j12 O="$out" ARCH=arm64 LLVM=1 HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld "KCFLAGS=-Werror -fdebug-prefix-map=$src/=/tb371fc/src/ -fdebug-prefix-map=$out/=/tb371fc/out/ -fdebug-prefix-map=/build/=/tb371fc/" "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" "PAHOLE_FLAGS=--btf_gen_floats -j1" "$@"
}
build_one olddefconfig
cmp "$out/.config" "$A/result/$i.config"
build_one Image.gz modules
cmp "$out/.config" "$A/result/$i.config"
cd "$out"
sha256sum .config arch/arm64/boot/Image arch/arm64/boot/Image.gz Module.symvers
wc -l modules.order
END
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$N/proc" || rc=99
 cmp out/.config "$C/installed.config" || rc=98
 sha256sum -c pre-attach/current.sha256 >/dev/null || rc=97
 echo "EXIT=$rc" | tee "$C/compare-build.exit"
 exit "$rc"
}
trap cleanup EXIT
bad=0
for v in six android gki; do
 echo "begin $v $(date -u +%FT%TZ)" | tee -a "$C/compare-build.log"
 rc=0
 env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh "/build/$A/run-variant.sh" "$v" > "$N/build/$A/$v-build.log" 2>&1 || rc=$?
 echo "$v build=$rc $(date -u +%FT%TZ)" | tee -a "$C/compare-build.log"
 cp "$N/build/$A/$v-build.log" "$C/$v-build.log"
 tail -6 "$C/$v-build.log"
 if [ "$rc" -ne 0 ]; then bad=1; fi
done
exit "$bad"
