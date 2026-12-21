#!/bin/sh
set -eu
set -o pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
B=$(cat "$P/root.txt")
test "$B" = /root/ack-10a.KE7rGK
for f in /proc/[0-9]*/comm; do
 if read -r c < "$f" 2>/dev/null; then case "$c" in apk|ninja|make|clang*|soong_build) echo BUSY; exit 21;; esac; fi
done
test "$(df -Pk /root | tail -1 | awk '{print $4}')" -gt 31000000
N=$(mktemp -d /root/ack-net.XXXXXX)
echo "$N" > "$P/net35-dir.txt"
echo "START_NET $N"
cd "$N"
cp -a "$B/bin" "$B/sbin" "$B/usr" "$B/lib" "$B/lib64" "$B/dev" "$B/clang-r596125" "$B/opt" "$B/var" .
mkdir tmp proc root etc build
cp -a "$B/build/src" "$B/build/out" "$B/build/live.config" "$B/build/live.sha256" build/
cd build
sed -e 's|^export PATH=/clang|export PATH=/opt/host-check:/clang|' -e '/^if \[ ! -e out\/.config/,$d' "$P/compile.sh" > network.sh
cat >> network.sh <<'SCRIPT'
cmp live.config out/.config
bash src/scripts/config --file out/.config \
 -e NETFILTER_XT_TARGET_CT -e NF_CONNTRACK_FTP -e NF_CONNTRACK_PPTP -e IP6_NF_MATCH_RPFILTER \
 -e NET_SCH_INGRESS -e NET_CLS_BPF
build olddefconfig
diff -U0 live.config out/.config > network.diff || test $? -eq 1
cat network.diff
for n in NETFILTER_XT_TARGET_CT NF_CONNTRACK_FTP NF_CONNTRACK_PPTP NF_CT_PROTO_GRE NF_NAT_FTP IP6_NF_MATCH_RPFILTER NET_SCH_INGRESS NET_CLS_BPF; do grep -x "CONFIG_$n=y" out/.config;done
build Image.gz modules
sha256sum out/Module.symvers out/.config out/arch/arm64/boot/Image
SCRIPT
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$N/proc" || rc=99
 echo "BUILD_EXIT=$rc" | tee "$P/net35.exit"
 tail -9 "$P/net35-build.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh /build/network.sh > "$P/net35-build.log" 2>&1
