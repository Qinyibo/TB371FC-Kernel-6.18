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
t=$(mktemp -d "$N/build/layout.XXXXXX")
tag=${t##*/}
echo "BEGIN $tag"
echo "$tag" > "$C/layoutpath"
T=$N/build/rules.r2s37K/result
test -s "$T/control/config"
for i in control QCOM_GDSC FORTIFY_SOURCE HARDENED_USERCOPY RANDOMIZE_BASE DEVMEM case-hardening DEFAULT_SECURITY_SELINUX case-lsm NR_CPUS NUMA case-cpus PM_USERSPACE_AUTOSLEEP DMABUF_HEAPS_CMA SCSI_UFS_CRYPTO BPF_LSM NF_TABLES ARM64_VA_BITS_39 RT_GROUP_SCHED EXPERT BOOT_CONFIG CGROUP_DEBUG DEBUG_INFO_REDUCED INIT_ON_ALLOC_DEFAULT_ON MODULE_SIG;do
 cmp "$T/$i/config" "$C/rules.r2s37K/$i.config"
 cp "$T/$i/config" "$t/$i.input"
 echo "$i" >> "$t/list"
done
for i in six android gki;do
 cmp "$A/result/$i.config" "$A/build-$i/.config"
 cp "$A/result/$i.config" "$t/$i.input"
 echo "$i" >> "$t/list"
done
sed -n '1,12p' network.sh > "$t/compile.sh"
cat >> "$t/compile.sh" <<'END'
t=/build/$1
out=$t/work
src=/build/audit.PncZov/reference
mkdir "$out" "$t/versions"
build_part(){
 make -C "$src" -j12 O="$out" ARCH=arm64 LLVM=1 HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld "KCFLAGS=-Werror -fdebug-prefix-map=$src/=/tb371fc/src/ -fdebug-prefix-map=$out/=/tb371fc/out/ -fdebug-prefix-map=/build/=/tb371fc/" "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" "PAHOLE_FLAGS=--btf_gen_floats -j1" "$@"
}
while read -r k; do
 cp "$t/$k.input" "$out/.config"
 if ! build_part olddefconfig > "$t/$k.log" 2>&1; then tail -15 "$t/$k.log"; exit 6; fi
 cmp "$t/$k.input" "$out/.config"
 if ! build_part kernel/module/version.o drivers/base/core.o mm/slub.o kernel/sched/core.o >> "$t/$k.log" 2>&1; then tail -15 "$t/$k.log";exit 7; fi
 cmp "$t/$k.input" "$out/.config"
 (cd "$out"
 for f in kernel/module/.version.o.cmd drivers/base/.core.o.cmd mm/.slub.o.cmd kernel/sched/.core.o.cmd;do
  grep '^#SYMVER ' "$f"
 done) > "$t/versions/$k.syms"
 case "$k" in
 control|QCOM_GDSC) ref=/build/out;;
 android|six|gki) ref=/build/audit.PncZov/build-$k;;
 *) ref=;;
 esac
 if [ -n "$ref" ];then
  awk 'NR==FNR {a[$2]=$1;next} $2 in a && $3!=a[$2] {print "CRC drift",$2; bad++} $2 in a {ok++} END{if(ok<100 || bad)exit 1}' "$ref/Module.symvers" "$t/versions/$k.syms"
 fi
 printf '%s ' "$k"; grep -m1 '^#SYMVER module_layout ' "$t/versions/$k.syms"
done < "$t/list"
END
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?;trap - EXIT
 umount "$N/proc" || rc=99
 cmp "$C/installed.config" out/.config || rc=98
 if [ -d "$t/versions" ];then cp -r "$t/versions" "$C/$tag";fi
 echo "EXIT=$rc" | tee "$C/$tag.exit"
 tail -9 "$C/$tag.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh "/build/$tag/compile.sh" "$tag" > "$C/$tag.log" 2>&1
