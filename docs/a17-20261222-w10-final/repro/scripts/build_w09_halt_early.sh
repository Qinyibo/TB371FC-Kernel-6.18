#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=<BASE_OVERLAY_GRAPH>
N=<ACK_BUILD_ROOT>
DIAG=<PROJECT_ROOT>/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w09haltearly-build"
mkdir -p "$OUT"
W=/var/tmp/w09haltearly-$$
mkdir -p "$W/upper" "$W/work" "$W/mnt"
cleanup() {
    umount "$W/mnt/proc" 2>/dev/null || true
    umount "$W/mnt" 2>/dev/null || true
    rm -rf "$W"
}
trap cleanup EXIT

mount -t overlay overlay -o "lowerdir=$SRC_GRAPH/upper:$N,upperdir=$W/upper,workdir=$W/work" "$W/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$W/mnt/proc"

patch -N "$W/mnt/build/src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" "$DIAG/w07-build/dpu-kms-w07-clean.patch"

python3 - "$W/mnt/build/src/drivers/gpu/drm/msm/msm_mdss.c" \
           "$W/mnt/build/src/kernel/reboot.c" <<'PY'
import sys

def rep1(path, anchor, repl):
    s = open(path).read()
    assert s.count(anchor) == 1, f'anchor mismatch in {path}: {anchor!r}'
    open(path, 'w').write(s.replace(anchor, repl, 1))

# 1) msm_mdss.c: halt bootloader firmware scanout ONCE on first msm_mdss_enable()
#    right after clk_bulk_prepare_enable() and before UBWC setup or any disable().
p = sys.argv[1]
rep1(p,
     '#include <linux/reset.h>\n',
     '#include <linux/reset.h>\n#include <linux/io.h>\n#include <linux/ktime.h>\n')
rep1(p,
     'static int msm_mdss_enable(struct msm_mdss *msm_mdss)\n{',
     r'''static bool w09h_done;
static void tb371fc_mdss_halt_fw_scanout(struct device *dev)
{
	static const u32 ctl_offs[6] = { 0x1000, 0x1200, 0x1400, 0x1600, 0x1800, 0x1a00 };
	static const u32 intf_offs[4] = { 0x6a000, 0x6a800, 0x6b000, 0x6b800 };
	u32 prev_f[4] = {}, prev_l[4] = {};
	u32 active = 0, still = 0, ctl_act = 0, fetch_act = 0;
	unsigned int i, stable = 0, ctl_tries = 0, ctl_fail = 0;
	bool have_prev = false;
	void __iomem *mdp;
	ktime_t start, deadline;
	s64 waited_us = 0;

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return;
	mdp = ioremap(0x0ae01000ULL, 0x6c000);
	if (!mdp) {
		dev_err(dev, "W09H ioremap failed\n");
		return;
	}
	for (i = 0; i < 6; i++) {
		ctl_act |= readl_relaxed(mdp + ctl_offs[i] + 0x0f4) ? BIT(i) : 0;
		fetch_act |= readl_relaxed(mdp + ctl_offs[i] + 0x0fc) ? BIT(i) : 0;
	}
	for (i = 0; i < 4; i++) {
		if (readl_relaxed(mdp + intf_offs[i] + 0x26c) & BIT(0))
			active |= BIT(i);
		writel_relaxed(0, mdp + intf_offs[i] + 0x000);
	}
	wmb();
	if (active) {
		start = ktime_get();
		deadline = ktime_add_ms(start, 30);
		do {
			bool unchanged = have_prev;
			still = 0;
			for (i = 0; i < 4; i++) {
				if (readl_relaxed(mdp + intf_offs[i] + 0x26c) & BIT(0)) {
					u32 fc = readl_relaxed(mdp + intf_offs[i] + 0x0ac);
					u32 lc = readl_relaxed(mdp + intf_offs[i] + 0x0b0);
					still |= BIT(i);
					if (!have_prev || fc != prev_f[i] || lc != prev_l[i])
						unchanged = false;
					prev_f[i] = fc;
					prev_l[i] = lc;
				}
			}
			have_prev = true;
			if (!still)
				break;
			if (unchanged && ++stable >= 2)
				break;
			if (!unchanged)
				stable = 0;
			usleep_range(1000, 1500);
		} while (ktime_compare(ktime_get(), deadline) < 0);
		waited_us = ktime_us_delta(ktime_get(), start);
	}
	for (i = 0; i < 6; i++) {
		unsigned int tries = 0;
		u32 st;
		writel_relaxed(1, mdp + ctl_offs[i] + 0x030);
		wmb();
		do {
			st = readl_relaxed(mdp + ctl_offs[i] + 0x030) & 1U;
			if (!st)
				break;
			tries++;
			ctl_tries++;
			usleep_range(100, 200);
		} while (tries < 250);
		if (st)
			ctl_fail |= BIT(i);
	}
	iounmap(mdp);
	pr_info("W09H halted fw scanout active=0x%x still=0x%x ctl_act=0x%x fetch_act=0x%x wait=%lldus ctl_tries=%u ctl_fail=0x%x\n",
		active, still, ctl_act, fetch_act, waited_us, ctl_tries, ctl_fail);
}

static int msm_mdss_enable(struct msm_mdss *msm_mdss)
{''')

rep1(p,
     '\tret = clk_bulk_prepare_enable(msm_mdss->num_clocks, msm_mdss->clocks);\n'
     '\tif (ret) {\n'
     '\t\tdev_err(msm_mdss->dev, "clock enable failed, ret:%d\\n", ret);\n'
     '\t\treturn ret;\n'
     '\t}\n',
     '\tret = clk_bulk_prepare_enable(msm_mdss->num_clocks, msm_mdss->clocks);\n'
     '\tif (ret) {\n'
     '\t\tdev_err(msm_mdss->dev, "clock enable failed, ret:%d\\n", ret);\n'
     '\t\treturn ret;\n'
     '\t}\n'
     '\tif (!w09h_done) {\n'
     '\t\tw09h_done = true;\n'
     '\t\ttb371fc_mdss_halt_fw_scanout(msm_mdss->dev);\n'
     '\t}\n'
     '\t{\n'
     '\t\textern void w09p_snap(const char *tag);\n'
     '\t\tw09p_snap("mdss_en_post_clk");\n'
     '\t}\n')

# 2) kernel/reboot.c: keep silent w09p_snap (only pr_emerg if >4ms) + sde54 dump
p = sys.argv[2]
rep1(p,
     '#include <linux/kmsg_dump.h>\n',
     '#include <linux/kmsg_dump.h>\n'
     '#include <linux/blkdev.h>\n'
     '#include <linux/device/class.h>\n'
     '#include <linux/fs.h>\n'
     '#include <linux/io.h>\n'
     '#include <linux/ktime.h>\n'
     '#include <linux/mutex.h>\n'
     '#include <linux/vmalloc.h>\n')

rep1(p,
     'void kernel_restart(char *cmd)\n{\n',
     r'''#define W08_DUMP_SZ (512U * 1024U)
static void w08_write_sde54(const char *cmd, const char *tag)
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
	    bdev_nr_bytes(bdev) < W08_DUMP_SZ) {
		fput(bf);
		return;
	}
	buf = vzalloc(W08_DUMP_SZ);
	if (!buf) {
		fput(bf);
		return;
	}
	kmsg_dump_rewind(&iter);
	kmsg_dump_get_buffer(&iter, true, buf + 128, W08_DUMP_SZ - 128, &dlen);
	hlen = scnprintf(buf, 128, "TB371FC_RBT_DUMP cmd=%s tag=%s len=%zu\n", cmd, tag, dlen);
	if (hlen < 128)
		memset(buf + hlen, ' ', 127 - hlen);
	buf[127] = '\n';
	kernel_write(bf, buf, W08_DUMP_SZ, &pos);
	sync_blockdev(bdev);
	fput(bf);
	vfree(buf);
}

static noinline u64 w09p_read_sum(const u64 *p, size_t nwords)
{
	u64 acc = 0;
	size_t i;

	for (i = 0; i < nwords; i += 8) {
		acc += READ_ONCE(p[i]) + READ_ONCE(p[i + 1]) +
		       READ_ONCE(p[i + 2]) + READ_ONCE(p[i + 3]) +
		       READ_ONCE(p[i + 4]) + READ_ONCE(p[i + 5]) +
		       READ_ONCE(p[i + 6]) + READ_ONCE(p[i + 7]);
	}
	return acc;
}

static noinline void w09p_write_pat(u64 *p, size_t nwords, u64 seed)
{
	size_t i;

	for (i = 0; i < nwords; i += 8) {
		WRITE_ONCE(p[i], seed);
		WRITE_ONCE(p[i + 1], seed);
		WRITE_ONCE(p[i + 2], seed);
		WRITE_ONCE(p[i + 3], seed);
		WRITE_ONCE(p[i + 4], seed);
		WRITE_ONCE(p[i + 5], seed);
		WRITE_ONCE(p[i + 6], seed);
		WRITE_ONCE(p[i + 7], seed);
	}
}

#define W09P_SZ (6U * 1024U * 1024U)
static DEFINE_MUTEX(w09p_mtx);
static void *w09p_buf;

void w09p_snap(const char *tag);
void w09p_snap(const char *tag)
{
	u64 t_us = ktime_get_boottime_ns() / 1000ULL;
	u64 t0, wr_us = 0, rd_us = 0, dummy;
	int cpu = raw_smp_processor_id();

	mutex_lock(&w09p_mtx);
	if (!w09p_buf)
		w09p_buf = vmalloc(W09P_SZ);
	if (w09p_buf) {
		w09p_write_pat(w09p_buf, W09P_SZ / 8U, 0x123456789abcdef0ULL);
		t0 = ktime_get_ns();
		w09p_write_pat(w09p_buf, W09P_SZ / 8U, 0x5a5aa5a511223344ULL);
		wr_us = (ktime_get_ns() - t0) / 1000ULL;
		t0 = ktime_get_ns();
		dummy = w09p_read_sum(w09p_buf, W09P_SZ / 8U);
		rd_us = (ktime_get_ns() - t0) / 1000ULL;
		asm volatile("" :: "r"(dummy));
	}
	mutex_unlock(&w09p_mtx);

	if (wr_us > 4000 || rd_us > 4000 || !strcmp(tag, "fail"))
		pr_emerg("W09P_SNAP[%s] t=%lluus cpu=%d wr6m=%lluus rd6m=%lluus\n",
			 tag, (unsigned long long)t_us, cpu,
			 (unsigned long long)wr_us, (unsigned long long)rd_us);
}

static void w08_dump_fail_kmsg(const char *cmd)
{
	w08_write_sde54(cmd, "pre");
	w09p_snap("fail");
	w08_write_sde54(cmd, "post");
}

void kernel_restart(char *cmd)
{
	if (cmd && (strstr(cmd, "apexd") || strstr(cmd, "vold")))
		w08_dump_fail_kmsg(cmd);
''')
PY

cat > "$W/mnt/build/w09haltearly_make.sh" <<'EOF'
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
    drivers/gpu/drm/msm/msm_mdss.o \
    drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o \
    kernel/reboot.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w09haltearly-kernel-id
echo W09HALTEARLY_BUILT
EOF
chmod +x "$W/mnt/build/w09haltearly_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w09haltearly_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -60 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w09haltearly-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W09HALTEARLY_KBUILD_DONE
