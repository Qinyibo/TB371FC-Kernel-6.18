#!/bin/sh
set -eu
set -o pipefail
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
export PATH=/usr/bin:/bin:/usr/sbin:/sbin LC_ALL=C
N=$(cat "$P/net35-dir.txt")
test "$N" = /root/ack-net.A9YKhA
cd "$N/build"
for f in /proc/[0-9]*/comm; do
 if read -r c < "$f" 2>/dev/null; then case "$c" in apk|ninja|make|clang*|soong_build) echo BUSY; exit 21;; esac; fi
done
exec 9>.compile-lock
flock -n 9
sed '/^cmp live.config/,$d' network.sh > net-go.sh
cat >> net-go.sh <<'EOF'
echo "9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config" | sha256sum -c -
build net/netfilter/nf_conntrack_proto_gre.o net/netfilter/nf_conntrack_standalone.o net/netfilter/nf_conntrack_pptp.o drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.o
build Image.gz modules
sha256sum out/Module.symvers out/.config out/arch/arm64/boot/Image
EOF
tag=net-go-$(date -u +%H%M%S)
echo "NET-REBUILD $tag"
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$N/proc" || rc=99
 echo "BUILD_EXIT=$rc" | tee "$P/$tag.exit"
 tail -7 "$P/$tag.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh /build/net-go.sh > "$P/$tag.log" 2>&1
