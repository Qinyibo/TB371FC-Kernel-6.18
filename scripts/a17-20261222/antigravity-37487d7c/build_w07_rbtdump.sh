#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
DIAG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w07rbt-build"
mkdir -p "$OUT"
W=/var/tmp/w07rbt-$$
mkdir -p "$W/upper" "$W/work" "$W/mnt"
cleanup() {
    umount "$W/mnt/proc" 2>/dev/null || true
    umount "$W/mnt" 2>/dev/null || true
    rm -rf "$W"
}
trap cleanup EXIT

mount -t overlay overlay -o "lowerdir=$SRC_GRAPH/upper:$N,upperdir=$W/upper,workdir=$W/work" "$W/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$W/mnt/proc"

# Apply exact W07 dpu_kms fix
patch -N "$W/mnt/build/src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" "$DIAG/w07-build/dpu-kms-w07-clean.patch"

# Add targeted dump in kernel_restart() when cmd contains "apexd" (before shutdown)
python3 - "$W/mnt/build/src/kernel/reboot.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()

inc_anchor = '#include <linux/kmsg_dump.h>\n'
inc_rep = (
    inc_anchor +
    '#include <linux/blkdev.h>\n'
    '#include <linux/device/class.h>\n'
    '#include <linux/fs.h>\n'
    '#include <linux/vmalloc.h>\n'
)
assert s.count(inc_anchor) == 1
s = s.replace(inc_anchor, inc_rep, 1)

fn_anchor = 'void kernel_restart(char *cmd)\n{\n'
fn_rep = r'''#define W07_DUMP_SZ (512U * 1024U)
static void w07_dump_apexd_kmsg(const char *cmd)
{
	struct kmsg_dump_iter iter;
	struct device *bdev_dev;
	struct file *bf;
	struct block_device *bdev;
	char *buf;
	size_t dlen = 0, hlen;
	loff_t pos = 0;

	bdev_dev = class_find_device_by_name(&block_class, "sde54");
	if (!bdev_dev)
		return;
	bf = bdev_file_open_by_dev(bdev_dev->devt, BLK_OPEN_WRITE, NULL, NULL);
	put_device(bdev_dev);
	if (IS_ERR(bf))
		return;
	bdev = file_bdev(bf);
	if (!bdev->bd_meta_info ||
	    strcmp((const char *)bdev->bd_meta_info->volname, "logdump") != 0 ||
	    bdev_nr_bytes(bdev) < W07_DUMP_SZ) {
		fput(bf);
		return;
	}
	buf = vzalloc(W07_DUMP_SZ);
	if (!buf) {
		fput(bf);
		return;
	}
	kmsg_dump_rewind(&iter);
	kmsg_dump_get_buffer(&iter, true, buf + 128, W07_DUMP_SZ - 128, &dlen);
	hlen = scnprintf(buf, 128, "TB371FC_RBT_DUMP cmd=%s len=%zu\n", cmd, dlen);
	if (hlen < 128)
		memset(buf + hlen, ' ', 127 - hlen);
	buf[127] = '\n';
	kernel_write(bf, buf, W07_DUMP_SZ, &pos);
	sync_blockdev(bdev);
	fput(bf);
	vfree(buf);
}

void kernel_restart(char *cmd)
{
	if (cmd && strstr(cmd, "apexd"))
		w07_dump_apexd_kmsg(cmd);
'''
assert s.count(fn_anchor) == 1
s = s.replace(fn_anchor, fn_rep, 1)
open(p, 'w').write(s)
PY

cat > "$W/mnt/build/w07rbt_make.sh" <<'EOF'
#!/bin/sh
set -eu
set -o pipefail
export HOME=/root LC_ALL=C ARCH=arm64 LLVM=1 PKG_CONFIG_PATH=/opt/cert/pkg
export PATH=/opt/host-check:/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026"
export KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
cd /build
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config' | sha256sum -c -
make -C /build/src -j12 O=/build/out ARCH=arm64 LLVM=1 \
    HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld \
    "KCFLAGS=-Werror -fdebug-prefix-map=/build/=/tb371fc/" \
    "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" \
    "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" \
    "PAHOLE_FLAGS=--btf_gen_floats -j1" \
    drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o kernel/reboot.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w07rbt-kernel-id
echo W07RBT_BUILT
EOF
chmod +x "$W/mnt/build/w07rbt_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w07rbt_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -50 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w07rbt-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W07RBT_KBUILD_DONE
