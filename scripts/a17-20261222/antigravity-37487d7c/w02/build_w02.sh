#!/bin/sh
set -eu
set -o pipefail
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
N=/root/ack-10a.KE7rGK
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/w08
W2=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/w02
R=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08
X=drivers/net/wireless/ath/ath11k
NAME=w02
H=/var/tmp/w8-01a2965a
D=$R/$NAME
export N W W2 R X NAME H D
if [ $# = 0 ]; then
    mkdir -p "$H"
    exec 8>>/root/ack-net.A9YKhA/build/.compile-lock
    flock -n 8 || exit 21
    exec 9>>"$N/build/.compile-lock"
    flock -n 9 || exit 22
    for p in /proc/[0-9]*/comm; do
      if read -r name < "$p"; then
        case "$name" in ninja|make|clang*|ld.lld|soong_build|unshare|chroot|patch|pahole) echo "busy $name"; exit 24;; esac
      fi
    done
    rm -rf "$D"
    mkdir "$D"
    A=$(mktemp -d "$H/g2.XXXXXX")
    PNS=$(readlink /proc/self/ns/mnt); export A PNS
    echo "$A" > "$D/run"
    mkdir "$A/upper" "$A/work" "$A/mnt"
    (cd "$N/build"; sha256sum src/$X/core.c src/$X/wow.c out/$X/ath11k.ko out/Module.symvers out/.config out/arch/arm64/boot/Image.gz) > "$D/base.sha256"
    rc=0
    unshare -m --net --propagation private --pid --fork --kill-child /bin/sh "$W2/build_w02.sh" private > "$D/graph.log" 2>&1 || rc=$?
    tail -30 "$D/graph.log"
    test -z "$(ls -A "$A/mnt")"
    (cd "$N/build"; sha256sum -c "$D/base.sha256")
    echo "$rc" > "$D/rc"
    exit "$rc"
fi
test "$PNS" != "$(readlink /proc/self/ns/mnt)"
test "$$" = 1
M=$A/mnt
mount -t overlay overlay -o "lowerdir=$N,upperdir=$A/upper,workdir=$A/work" "$M"
mount -t proc -o nosuid,nodev,noexec proc "$M/proc"
cd "$M/build"
cmp src/$X/core.c "$W/base/src/$X/core.c"
cmp src/$X/wow.c "$W/base/$X/wow.c"
echo "c214b7dd12acfec39d8174894101cf713d322674349c0e29f1694202cbb5fd05  out/.config
bc481e5ebb8237c661d3434e7b78c9a7cb0ed5ff0e655383d8614c05c4a38112  out/Module.symvers" | sha256sum -c -
sed '/^if \[ ! -e out\/.config/,$d' compile.sh > wo-build.sh
cat >> wo-build.sh <<'INSIDE'
X=drivers/net/wireless/ath/ath11k
export PATH=/opt/host-check:$PATH
if [ "$1" != original ]; then
    build modules
fi
llvm-strip --strip-debug -o "/build/$1.ko" "out/$X/ath11k.ko"
llvm-strip --strip-debug -o "/build/pci.ko" "out/$X/ath11k_pci.ko"
llvm-readelf -n "$1.ko" | grep 'Build ID:'
sha256sum "$1.ko" pci.ko
INSIDE
run_build() {
    tag=$1
    echo phase "$tag" "$(date -u +%FT%TZ)"
    env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$M" /bin/sh /build/wo-build.sh "$tag" > "$D/$tag.log" 2>&1 || { rc=$?; tail -25 "$D/$tag.log"; return "$rc"; }
    tail -4 "$D/$tag.log"
    cmp pci.ko "$W/base/ath11k_pci.ko"
    cmp out/.config "$N/build/out/.config"
    cmp out/arch/arm64/boot/Image.gz "$N/build/out/arch/arm64/boot/Image.gz"
    cp "$tag.ko" "$D/$tag.ko"
}
run_build original
cp "$W/0000-retain-wr01.patch" "$D/"
(cd src; patch --no-backup-if-mismatch -N -F0 -p1 < "$D/0000-retain-wr01.patch")
cmp src/$X/core.c "$W/new/$X/core.c"
touch src/$X/wow.c
run_build control
if cmp -s control.ko "$W/base/ath11k.ko"; then echo WR01_EXACT; else echo CHECK_WR01; exit 41; fi

# Generate clean exact diff against base wow.c via Python helper
cp "src/$X/wow.c" "$D/wow.orig.c"
python3 - <<'PY'
from pathlib import Path
import os, difflib
p = Path('src/drivers/net/wireless/ath/ath11k/wow.c')
orig = p.read_text()
old_inc = '#include <linux/delay.h>\n'
new_inc = '#include <linux/delay.h>\n#include <linux/property.h>\n'
assert orig.count(old_inc) == 1
s = orig.replace(old_inc, new_inc, 1)

old_fn = '\tpno->passive_max_time = WMI_PASSIVE_MAX_CHANNEL_TIME;\n\n\treturn 0;\n}\n'
new_fn = '''\tpno->passive_max_time = WMI_PASSIVE_MAX_CHANNEL_TIME;

\treturn 0;
}

/* On wake-capable boards, wake only on inbound TCP SYN (0x02) or
 * PSH+ACK (0x18) so background UDP/mDNS/ARP and 1-byte TCP keepalives
 * do not break s2idle. Native 802.11 prepends WOW_HDR_LEN before IP.
 */
static int ath11k_wow_add_tcp_wake_patterns(struct ath11k_vif *arvif)
{
\tstruct ath11k *ar = arvif->ar;
\tbool native_wifi = ar->wmi->wmi_ab->wlan_resource_config.rx_decap_mode ==
\t\t\t   ATH11K_HW_TXRX_NATIVE_WIFI;
\tu32 off = native_wifi ? (WOW_HDR_LEN - 2) : (ETH_HLEN - 2);
\tu8 pat[56];
\tu8 mask[56];
\tstatic const u8 flags[2] = { 0x18, 0x02 };
\tu32 id = 0;
\tint i, ret;

\t/* IPv4 (0x0800, IHL=5, TCP=6): proto at +11, flags at +35 (len=36). */
\tfor (i = 0; i < ARRAY_SIZE(flags); i++) {
\t\tmemset(pat, 0, 36);
\t\tmemset(mask, 0, 36);
\t\tpat[0] = 0x08; mask[0] = 0xff;
\t\tpat[1] = 0x00; mask[1] = 0xff;
\t\tpat[2] = 0x45; mask[2] = 0xff;
\t\tpat[11] = IPPROTO_TCP; mask[11] = 0xff;
\t\tpat[35] = flags[i]; mask[35] = 0xff;
\t\tret = ath11k_wmi_wow_add_pattern(ar, arvif->vdev_id, id++,
\t\t\t\t\t\t pat, mask, 36, off);
\t\tif (ret)
\t\t\treturn ret;
\t}

\t/* IPv6 (0x86dd, nexthdr=6): proto at +8, flags at +55 (len=56). */
\tfor (i = 0; i < ARRAY_SIZE(flags); i++) {
\t\tmemset(pat, 0, 56);
\t\tmemset(mask, 0, 56);
\t\tpat[0] = 0x86; mask[0] = 0xff;
\t\tpat[1] = 0xdd; mask[1] = 0xff;
\t\tpat[8] = IPPROTO_TCP; mask[8] = 0xff;
\t\tpat[55] = flags[i]; mask[55] = 0xff;
\t\tret = ath11k_wmi_wow_add_pattern(ar, arvif->vdev_id, id++,
\t\t\t\t\t\t pat, mask, 56, off);
\t\tif (ret)
\t\t\treturn ret;
\t}

\treturn 0;
}
'''
assert s.count(old_fn) == 1
s = s.replace(old_fn, new_fn, 1)

old_hk = '\t\t\t__set_bit(WOW_CSA_IE_EVENT, &wow_mask);\n\t\t}\n'
new_hk = '''\t\t\t__set_bit(WOW_CSA_IE_EVENT, &wow_mask);
\t\t}

\t\tif (wowlan->gtk_rekey_failure)
\t\t\t__set_bit(WOW_GTK_ERR_EVENT, &wow_mask);

\t\t/* Userspace selects connected standby. Respect explicit filters. */
\t\tif (wowlan->disconnect && arvif->is_up && !wowlan->n_patterns &&
\t\t    !wowlan->nd_config && !arvif->vif->p2p &&
\t\t    device_property_read_bool(ar->ab->dev, "wakeup-source")) {
\t\t\tret = ath11k_wow_add_tcp_wake_patterns(arvif);
\t\t\tif (ret)
\t\t\t\treturn ret;
\t\t\t__set_bit(WOW_PATTERN_MATCH_EVENT, &wow_mask);
\t\t}
'''
assert s.count(old_hk) == 1
s = s.replace(old_hk, new_hk, 1)

diff = ''.join(difflib.unified_diff(
    orig.splitlines(True), s.splitlines(True),
    fromfile='a/drivers/net/wireless/ath/ath11k/wow.c',
    tofile='b/drivers/net/wireless/ath/ath11k/wow.c',
))
out = Path(os.environ['D']) / '0001-ath11k-wake.patch'
out.write_text(diff)
Path(os.environ['D'], 'wow.new.c').write_text(s)
PY

delta() {
    (cd src; patch --no-backup-if-mismatch "$1" -F0 -p1 < "$D/0001-ath11k-wake.patch")
}
delta -N
cmp src/$X/wow.c "$D/wow.new.c"
run_build candidate
! cmp -s control.ko candidate.ko
delta -R
cmp src/$X/wow.c "$W/base/$X/wow.c"
run_build reverse
cmp reverse.ko control.ko
delta -N
run_build repeat
cmp repeat.ko candidate.ko
echo REVERSED_AND_REPEATED
