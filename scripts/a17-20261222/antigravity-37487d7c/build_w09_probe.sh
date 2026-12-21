#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
DIAG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w09probe-build"
mkdir -p "$OUT"
W=/var/tmp/w09probe-$$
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

python3 - "$W/mnt/build/src/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c" \
           "$W/mnt/build/src/kernel/reboot.c" \
           "$W/mnt/build/src/fs/erofs/decompressor.c" \
           "$W/mnt/build/src/fs/erofs/inode.c" <<'PY'
import sys

# 1) arm-smmu-qcom.c: instrument qcom_smmu_tlb_sync()
p = sys.argv[1]
s = open(p).read()
if '#include <linux/ktime.h>' not in s:
    inc = '#include <linux/of_device.h>\n'
    assert s.count(inc) == 1
    s = s.replace(inc, inc + '#include <linux/ktime.h>\n', 1)

old_fn = r'''static void qcom_smmu_tlb_sync(struct arm_smmu_device *smmu, int page,
				int sync, int status)
{
	unsigned int spin_cnt, delay;
	u32 reg;

	arm_smmu_writel(smmu, page, sync, QCOM_DUMMY_VAL);
	for (delay = 1; delay < TLB_LOOP_TIMEOUT; delay *= 2) {
		for (spin_cnt = TLB_SPIN_COUNT; spin_cnt > 0; spin_cnt--) {
			reg = arm_smmu_readl(smmu, page, status);
			if (!(reg & ARM_SMMU_sTLBGSTATUS_GSACTIVE))
				return;
			cpu_relax();
		}
		udelay(delay);
	}

	qcom_smmu_tlb_sync_debug(smmu);
}'''
new_fn = r'''static atomic64_t w09_tlb_calls = ATOMIC64_INIT(0);
static atomic64_t w09_tlb_slow10 = ATOMIC64_INIT(0);
static atomic64_t w09_tlb_slow100 = ATOMIC64_INIT(0);
static atomic64_t w09_tlb_timeouts = ATOMIC64_INIT(0);
static atomic64_t w09_tlb_total_ns = ATOMIC64_INIT(0);
static atomic64_t w09_tlb_max_ns = ATOMIC64_INIT(0);
static atomic_t w09_tlb_logged = ATOMIC_INIT(0);

void w09_smmu_tlb_stats(u64 *calls, u64 *slow10, u64 *slow100, u64 *timeouts,
			u64 *max_us, u64 *total_us);
void w09_smmu_tlb_stats(u64 *calls, u64 *slow10, u64 *slow100, u64 *timeouts,
			u64 *max_us, u64 *total_us)
{
	*calls = (u64)atomic64_read(&w09_tlb_calls);
	*slow10 = (u64)atomic64_read(&w09_tlb_slow10);
	*slow100 = (u64)atomic64_read(&w09_tlb_slow100);
	*timeouts = (u64)atomic64_read(&w09_tlb_timeouts);
	*max_us = (u64)atomic64_read(&w09_tlb_max_ns) / 1000ULL;
	*total_us = (u64)atomic64_read(&w09_tlb_total_ns) / 1000ULL;
}

static void w09_tlb_record(u64 dt_ns, bool timed_out, struct arm_smmu_device *smmu, int page, int status)
{
	s64 prev;

	atomic64_inc(&w09_tlb_calls);
	atomic64_add((s64)dt_ns, &w09_tlb_total_ns);
	if (dt_ns >= 10000ULL)
		atomic64_inc(&w09_tlb_slow10);
	if (dt_ns >= 100000ULL)
		atomic64_inc(&w09_tlb_slow100);
	if (timed_out)
		atomic64_inc(&w09_tlb_timeouts);
	prev = atomic64_read(&w09_tlb_max_ns);
	while ((s64)dt_ns > prev) {
		s64 got = atomic64_cmpxchg(&w09_tlb_max_ns, prev, (s64)dt_ns);
		if (got == prev)
			break;
		prev = got;
	}
	if ((timed_out || dt_ns >= 1000000ULL) && atomic_inc_return(&w09_tlb_logged) <= 8)
		pr_emerg("W09_SMMU_TLB %s dev=%s page=%d st=0x%x dt_us=%llu\n",
			 timed_out ? "TIMEOUT" : "SLOW", dev_name(smmu->dev),
			 page, status, (unsigned long long)(dt_ns / 1000ULL));
}

static void qcom_smmu_tlb_sync(struct arm_smmu_device *smmu, int page,
				int sync, int status)
{
	unsigned int spin_cnt, delay;
	u64 t0 = ktime_get_mono_fast_ns();
	u32 reg;

	arm_smmu_writel(smmu, page, sync, QCOM_DUMMY_VAL);
	for (delay = 1; delay < TLB_LOOP_TIMEOUT; delay *= 2) {
		for (spin_cnt = TLB_SPIN_COUNT; spin_cnt > 0; spin_cnt--) {
			reg = arm_smmu_readl(smmu, page, status);
			if (!(reg & ARM_SMMU_sTLBGSTATUS_GSACTIVE)) {
				w09_tlb_record(ktime_get_mono_fast_ns() - t0, false, smmu, page, status);
				return;
			}
			cpu_relax();
		}
		udelay(delay);
	}

	w09_tlb_record(ktime_get_mono_fast_ns() - t0, true, smmu, page, status);
	qcom_smmu_tlb_sync_debug(smmu);
}'''
assert s.count(old_fn) == 1, 'qcom_smmu_tlb_sync anchor mismatch'
s = s.replace(old_fn, new_fn, 1)
open(p, 'w').write(s)

# 2) kernel/reboot.c: W09 P-B benchmark (add/L1/L3/DDR/ptr_chase/TLBI + SMMU stats + EPSS-L3/cpufreq-hw regs)
p = sys.argv[2]
s = open(p).read()
inc_anchor = '#include <linux/kmsg_dump.h>\n'
inc_rep = (
    inc_anchor +
    '#include <asm/tlbflush.h>\n'
    '#include <linux/blkdev.h>\n'
    '#include <linux/cpufreq.h>\n'
    '#include <linux/debugfs.h>\n'
    '#include <linux/device/class.h>\n'
    '#include <linux/fs.h>\n'
    '#include <linux/io.h>\n'
    '#include <linux/ktime.h>\n'
    '#include <linux/seq_file.h>\n'
    '#include <linux/vmalloc.h>\n'
)
assert s.count(inc_anchor) == 1
s = s.replace(inc_anchor, inc_rep, 1)

fn_anchor = 'void kernel_restart(char *cmd)\n{\n'
fn_rep = r'''extern void w09_smmu_tlb_stats(u64 *calls, u64 *slow10, u64 *slow100, u64 *timeouts,
				u64 *max_us, u64 *total_us);

#define W08_DUMP_SZ (512U * 1024U)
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

static void w09_run_pb(const char *tag, struct seq_file *m)
{
	u64 t0, t1, acc = 0, sctlr = 0, cntfrq = 0;
	u64 add_us, l1_us = 0, l3_us = 0, ddr_us = 0, chase_us = 0, tlbi_us = 0;
	u64 sc = 0, s10 = 0, s100 = 0, sto = 0, smax = 0, stot = 0;
	u32 l3_ps = 0, c0_ps = 0, c0_ds = 0, c4_ps = 0, c4_ds = 0, c7_ps = 0, c7_ds = 0;
	u32 gfsr = 0, gfar_lo = 0, gfar_hi = 0;
	void *a = NULL, *b = NULL, *tp = NULL;
	void __iomem *mm;
	unsigned int i;
	int c, cur = raw_smp_processor_id();

	w09_smmu_tlb_stats(&sc, &s10, &s100, &sto, &smax, &stot);

	t0 = ktime_get_ns();
	for (i = 0; i < 5000000U; i++) {
		asm volatile("add %0, %0, #1" : "+r"(acc));
		asm volatile("" ::: "memory");
	}
	t1 = ktime_get_ns();
	add_us = (t1 - t0) / 1000ULL;
	asm volatile("mrs %0, sctlr_el1" : "=r"(sctlr));
	asm volatile("mrs %0, cntfrq_el0" : "=r"(cntfrq));

	a = vmalloc(32U * 1024U * 1024U);
	b = vmalloc(32U * 1024U * 1024U);
	if (a && b) {
		u32 *tab = a;
		u32 mask = (4U * 1024U * 1024U) - 1U;
		u32 idx = 0;

		/* Warm 32M to fault in pages */
		memset(a, 0x5a, 32U * 1024U * 1024U);
		memset(b, 0xa5, 32U * 1024U * 1024U);

		/* L1: 32 KiB x 2048 = 64 MiB */
		t0 = ktime_get_ns();
		for (i = 0; i < 2048U; i++) {
			memcpy(b, a, 32U * 1024U);
			asm volatile("" ::: "memory");
		}
		l1_us = (ktime_get_ns() - t0) / 1000ULL;

		/* L2/L3: 1 MiB x 64 = 64 MiB */
		t0 = ktime_get_ns();
		for (i = 0; i < 64U; i++) {
			memcpy(b, a, 1U * 1024U * 1024U);
			asm volatile("" ::: "memory");
		}
		l3_us = (ktime_get_ns() - t0) / 1000ULL;

		/* DDR: 32 MiB x 4 = 128 MiB */
		t0 = ktime_get_ns();
		for (i = 0; i < 4U; i++) {
			memcpy(b, a, 32U * 1024U * 1024U);
			asm volatile("" ::: "memory");
		}
		ddr_us = (ktime_get_ns() - t0) / 1000ULL;

		/* Full-period LCG random pointer chase across 16 MiB (4M u32 nodes), 1M hops */
		for (i = 0; i <= mask; i++)
			tab[i] = (i * 1664525U + 1013904223U) & mask;
		t0 = ktime_get_ns();
		for (i = 0; i < 1000000U; i++)
			idx = READ_ONCE(tab[idx]);
		chase_us = (ktime_get_ns() - t0) / 1000ULL;
		asm volatile("" :: "r"(idx));
	}
	vfree(a);
	vfree(b);

	tp = vmalloc(PAGE_SIZE);
	if (tp) {
		unsigned long va = (unsigned long)tp;

		memset(tp, 1, PAGE_SIZE);
		t0 = ktime_get_ns();
		for (i = 0; i < 1000U; i++)
			flush_tlb_kernel_range(va, va + PAGE_SIZE);
		tlbi_us = (ktime_get_ns() - t0) / 1000ULL;
		vfree(tp);
	}

	mm = ioremap(0x15000000ULL, 0x100);
	if (mm) {
		gfsr = readl_relaxed(mm + 0x48);
		gfar_lo = readl_relaxed(mm + 0x40);
		gfar_hi = readl_relaxed(mm + 0x44);
		iounmap(mm);
	}
	mm = ioremap(0x18590000ULL, 0x4000);
	if (mm) {
		l3_ps = readl_relaxed(mm + 0x0320);
		c0_ds = readl_relaxed(mm + 0x1020);
		c0_ps = readl_relaxed(mm + 0x1320);
		c4_ds = readl_relaxed(mm + 0x2020);
		c4_ps = readl_relaxed(mm + 0x2320);
		c7_ds = readl_relaxed(mm + 0x3020);
		c7_ps = readl_relaxed(mm + 0x3320);
		iounmap(mm);
	}

	pr_emerg("W09_PB[%s] cpu=%d c0=%u c4=%u c7=%u sctlr=0x%llx cntfrq=%llu\n",
		 tag, cur, cpufreq_quick_get(0), cpufreq_quick_get(4), cpufreq_quick_get(7),
		 (unsigned long long)sctlr, (unsigned long long)cntfrq);
	pr_emerg("W09_BW[%s] add5m_us=%llu l1_64m_us=%llu l3_64m_us=%llu ddr_128m_us=%llu chase1m_us=%llu tlbi1k_us=%llu\n",
		 tag, (unsigned long long)add_us, (unsigned long long)l1_us,
		 (unsigned long long)l3_us, (unsigned long long)ddr_us,
		 (unsigned long long)chase_us, (unsigned long long)tlbi_us);
	pr_emerg("W09_SMMU[%s] calls=%llu slow10=%llu slow100=%llu to=%llu max_us=%llu tot_us=%llu gfsr=0x%x gfar=0x%x%08x\n",
		 tag, (unsigned long long)sc, (unsigned long long)s10,
		 (unsigned long long)s100, (unsigned long long)sto,
		 (unsigned long long)smax, (unsigned long long)stot,
		 gfsr, gfar_hi, gfar_lo);
	pr_emerg("W09_EPSS[%s] l3_ps=0x%x c0_ps=0x%x/ds=0x%x c4_ps=0x%x/ds=0x%x c7_ps=0x%x/ds=0x%x\n",
		 tag, l3_ps, c0_ps, c0_ds, c4_ps, c4_ds, c7_ps, c7_ds);

	if (m) {
		seq_printf(m, "W09_PB[%s] cpu=%d c0=%u c4=%u c7=%u sctlr=0x%llx\n",
			   tag, cur, cpufreq_quick_get(0), cpufreq_quick_get(4), cpufreq_quick_get(7),
			   (unsigned long long)sctlr);
		seq_printf(m, "W09_BW[%s] add5m_us=%llu l1_64m_us=%llu l3_64m_us=%llu ddr_128m_us=%llu chase1m_us=%llu tlbi1k_us=%llu\n",
			   tag, (unsigned long long)add_us, (unsigned long long)l1_us,
			   (unsigned long long)l3_us, (unsigned long long)ddr_us,
			   (unsigned long long)chase_us, (unsigned long long)tlbi_us);
		seq_printf(m, "W09_SMMU[%s] calls=%llu slow10=%llu slow100=%llu to=%llu max_us=%llu tot_us=%llu gfsr=0x%x\n",
			   tag, (unsigned long long)sc, (unsigned long long)s10,
			   (unsigned long long)s100, (unsigned long long)sto,
			   (unsigned long long)smax, (unsigned long long)stot, gfsr);
		seq_printf(m, "W09_EPSS[%s] l3_ps=0x%x c0_ps=0x%x/ds=0x%x c4_ps=0x%x/ds=0x%x c7_ps=0x%x/ds=0x%x\n",
			   tag, l3_ps, c0_ps, c0_ds, c4_ps, c4_ds, c7_ps, c7_ds);
	}
	(void)c;
}

static int w09_pb_show(struct seq_file *m, void *v)
{
	w09_run_pb("live", m);
	return 0;
}

static int w09_pb_open(struct inode *inode, struct file *file)
{
	return single_open(file, w09_pb_show, NULL);
}

static const struct file_operations w09_pb_fops = {
	.open = w09_pb_open,
	.read = seq_read,
	.llseek = seq_lseek,
	.release = single_release,
};

static int __init w09_pb_debugfs_init(void)
{
	debugfs_create_file("w09_pb", 0444, NULL, NULL, &w09_pb_fops);
	return 0;
}
late_initcall(w09_pb_debugfs_init);

static void w08_dump_apexd_kmsg(const char *cmd)
{
	w08_write_sde54(cmd, "pre");
	w09_run_pb("apexd", NULL);
	w08_write_sde54(cmd, "post");
}

void kernel_restart(char *cmd)
{
	if (cmd && strstr(cmd, "apexd"))
		w08_dump_apexd_kmsg(cmd);
'''
assert s.count(fn_anchor) == 1
s = s.replace(fn_anchor, fn_rep, 1)
open(p, 'w').write(s)

# 3) fs/erofs/decompressor.c: safe W08_EROFS log + SMMU TLB stats (no dc ivac, no vmap)
p = sys.argv[3]
s = open(p).read()
inc2 = '#include "compress.h"\n'
assert s.count(inc2) == 1
s = s.replace(inc2, inc2 + '#include <linux/cpufreq.h>\n', 1)
dec_anchor = (
    '\tif (ret != rq->outputsize) {\n'
    '\t\terofs_err(rq->sb, "failed to decompress %d in[%u, %u] out[%u]",\n'
    '\t\t\t  ret, rq->inputsize, inputmargin, rq->outputsize);\n'
)
dec_rep = r'''	if (ret != rq->outputsize) {
		static atomic_t xray_cnt = ATOMIC_INIT(0);
		int n = atomic_inc_return(&xray_cnt);

		erofs_err(rq->sb, "failed to decompress %d in[%u, %u] out[%u]",
			  ret, rq->inputsize, inputmargin, rq->outputsize);
		if (n <= 4) {
			phys_addr_t pa = page_to_phys(*rq->in);

			pr_emerg("W08_EROFS[%d] cpu=%d c0=%u c4=%u c7=%u map=%d pa=%pa in_off=%u\n",
				 n, raw_smp_processor_id(),
				 cpufreq_quick_get(0), cpufreq_quick_get(4), cpufreq_quick_get(7),
				 maptype, &pa, inputmargin);
			print_hex_dump(KERN_EMERG, "W08_SRC: ", DUMP_PREFIX_OFFSET, 16, 1,
				       src + inputmargin, min_t(unsigned int, rq->inputsize, 64), true);
		}
'''
assert s.count(dec_anchor) == 1
s = s.replace(dec_anchor, dec_rep, 1)
open(p, 'w').write(s)

# 4) fs/erofs/inode.c: safe W08_INODE log
p = sys.argv[4]
s = open(p).read()
inc3 = '#include "xattr.h"\n'
assert s.count(inc3) == 1
s = s.replace(inc3, inc3 + '#include <linux/cpufreq.h>\n', 1)
ino_anchor = (
    '\tdefault:\n'
    '\t\terofs_err(sb, "bogus i_mode (%o) @ nid %llu", inode->i_mode,\n'
    '\t\t\t  vi->nid);\n'
)
ino_rep = r'''	default:
		erofs_err(sb, "bogus i_mode (%o) @ nid %llu", inode->i_mode,
			  vi->nid);
		{
			phys_addr_t pa = virt_addr_valid(ptr) ? virt_to_phys(ptr) : 0;

			pr_emerg("W08_INODE cpu=%d blk=%llu ofs=%u pa=%pa\n",
				 raw_smp_processor_id(), (unsigned long long)blkaddr, ofs, &pa);
			print_hex_dump(KERN_EMERG, "W08_INO: ", DUMP_PREFIX_OFFSET, 16, 1,
				       ptr + ofs, min_t(unsigned int, 64, sb->s_blocksize - ofs), true);
		}
'''
assert s.count(ino_anchor) == 1
s = s.replace(ino_anchor, ino_rep, 1)
open(p, 'w').write(s)
PY

cat > "$W/mnt/build/w09probe_make.sh" <<'EOF'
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
    drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o \
    drivers/iommu/arm/arm-smmu/arm-smmu-qcom.o \
    kernel/reboot.o fs/erofs/decompressor.o fs/erofs/inode.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w09probe-kernel-id
echo W09PROBE_BUILT
EOF
chmod +x "$W/mnt/build/w09probe_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w09probe_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -50 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w09probe-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W09PROBE_KBUILD_DONE