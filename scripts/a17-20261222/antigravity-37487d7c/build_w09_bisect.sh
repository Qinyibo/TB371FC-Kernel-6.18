#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
DIAG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w09bisect-build"
mkdir -p "$OUT"
W=/var/tmp/w09bisect-$$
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

python3 - "$W/mnt/build/src/drivers/interconnect/qcom/bcm-voter.c" \
           "$W/mnt/build/src/drivers/cpufreq/qcom-cpufreq-hw.c" \
           "$W/mnt/build/src/init/initramfs.c" \
           "$W/mnt/build/src/drivers/ufs/host/ufs-qcom.c" \
           "$W/mnt/build/src/drivers/pci/controller/dwc/pcie-qcom.c" \
           "$W/mnt/build/src/drivers/pmdomain/core.c" \
           "$W/mnt/build/src/init/main.c" \
           "$W/mnt/build/src/kernel/reboot.c" <<'PY'
import sys

# 1) bcm-voter.c: record commits in [800..2350]ms window + summary
p = sys.argv[1]
s = open(p).read()
inc_b = '#include <linux/platform_device.h>\n'
assert s.count(inc_b) == 1
s = s.replace(inc_b, inc_b + '#include <linux/ktime.h>\n#include <linux/seq_file.h>\n#include <linux/spinlock.h>\n', 1)

rec_anchor = 'static DEFINE_MUTEX(bcm_voter_lock);\n'
rec_code = r'''static DEFINE_MUTEX(bcm_voter_lock);

#define W09B_WIN_N 48
struct w09b_bcm_ent {
	u64 t_ms;
	int amc_ret, wake_ret, sleep_ret, n_bcms;
	u64 mc0_x, mc0_y, sh0_x, sh0_y, acv_x, acv_y;
	char first[12];
};
static DEFINE_SPINLOCK(w09b_bcm_lock);
static struct w09b_bcm_ent w09b_win[W09B_WIN_N];
static u32 w09b_win_n, w09b_seq;
static u64 w09b_mc0_y, w09b_sh0_y;

void w09b_bcm_summary(u32 *seq, u64 *mc0_y, u64 *sh0_y);
void w09b_bcm_summary(u32 *seq, u64 *mc0_y, u64 *sh0_y)
{
	unsigned long f;

	spin_lock_irqsave(&w09b_bcm_lock, f);
	*seq = w09b_seq;
	*mc0_y = w09b_mc0_y;
	*sh0_y = w09b_sh0_y;
	spin_unlock_irqrestore(&w09b_bcm_lock, f);
}

void w09b_bcm_dump(struct seq_file *m);
void w09b_bcm_dump(struct seq_file *m)
{
	static struct w09b_bcm_ent snap[W09B_WIN_N];
	unsigned long f;
	u32 n, i;

	spin_lock_irqsave(&w09b_bcm_lock, f);
	n = w09b_win_n;
	memcpy(snap, w09b_win, sizeof(snap));
	spin_unlock_irqrestore(&w09b_bcm_lock, f);
	pr_emerg("W09B_BCM_WIN n=%u total=%u\n", n, w09b_seq);
	for (i = 0; i < n; i++) {
		const struct w09b_bcm_ent *e = &snap[i];

		pr_emerg("W09B_BCM[%u] t=%llums n=%d f=%s r=%d/%d/%d mc0=%llu/%llu sh0=%llu/%llu acv=%llu/%llu\n",
			 i, (unsigned long long)e->t_ms, e->n_bcms, e->first,
			 e->amc_ret, e->wake_ret, e->sleep_ret,
			 (unsigned long long)e->mc0_x, (unsigned long long)e->mc0_y,
			 (unsigned long long)e->sh0_x, (unsigned long long)e->sh0_y,
			 (unsigned long long)e->acv_x, (unsigned long long)e->acv_y);
	}
}
'''
assert s.count(rec_anchor) == 1
s = s.replace(rec_anchor, rec_code, 1)

old_commit = '''	int ret = 0;

	if (!voter)
		return 0;

	mutex_lock(&voter->lock);
	list_for_each_entry(bcm, &voter->commit_list, list) {
		if (bcm->enable_mask)
			bcm_aggregate_mask(bcm);
		else
			bcm_aggregate(bcm);
	}'''
new_commit = '''	struct w09b_bcm_ent w09e = {};
	unsigned long w09f;
	int ret = 0;

	if (!voter)
		return 0;

	w09e.t_ms = ktime_get_boottime_ns() / 1000000ULL;
	mutex_lock(&voter->lock);
	list_for_each_entry(bcm, &voter->commit_list, list) {
		if (bcm->enable_mask)
			bcm_aggregate_mask(bcm);
		else
			bcm_aggregate(bcm);
		if (!w09e.n_bcms && bcm->name)
			strscpy(w09e.first, bcm->name, sizeof(w09e.first));
		w09e.n_bcms++;
		if (bcm->name && !strcmp(bcm->name, "MC0")) {
			w09e.mc0_x = bcm->vote_x[QCOM_ICC_BUCKET_AMC];
			w09e.mc0_y = bcm->vote_y[QCOM_ICC_BUCKET_AMC];
		} else if (bcm->name && !strcmp(bcm->name, "SH0")) {
			w09e.sh0_x = bcm->vote_x[QCOM_ICC_BUCKET_AMC];
			w09e.sh0_y = bcm->vote_y[QCOM_ICC_BUCKET_AMC];
		} else if (bcm->name && !strcmp(bcm->name, "ACV")) {
			w09e.acv_x = bcm->vote_x[QCOM_ICC_BUCKET_AMC];
			w09e.acv_y = bcm->vote_y[QCOM_ICC_BUCKET_AMC];
		}
	}'''
assert s.count(old_commit) == 1
s = s.replace(old_commit, new_commit, 1)

old_amc = '''	ret = rpmh_write_batch(voter->dev, RPMH_ACTIVE_ONLY_STATE,
			       cmds, commit_idx);
	if (ret) {
		pr_err("Error sending AMC RPMH requests (%d)\\n", ret);
		goto out;
	}'''
new_amc = '''	ret = rpmh_write_batch(voter->dev, RPMH_ACTIVE_ONLY_STATE,
			       cmds, commit_idx);
	w09e.amc_ret = ret;
	if (ret) {
		pr_err("Error sending AMC RPMH requests (%d)\\n", ret);
		goto out;
	}'''
assert s.count(old_amc) == 1
s = s.replace(old_amc, new_amc, 1)

old_ws = '''	ret = rpmh_write_batch(voter->dev, RPMH_WAKE_ONLY_STATE, cmds, commit_idx);
	if (ret) {
		pr_err("Error sending WAKE RPMH requests (%d)\\n", ret);
		goto out;
	}

	tcs_list_gen(voter, QCOM_ICC_BUCKET_SLEEP, cmds, commit_idx);

	ret = rpmh_write_batch(voter->dev, RPMH_SLEEP_STATE, cmds, commit_idx);
	if (ret) {
		pr_err("Error sending SLEEP RPMH requests (%d)\\n", ret);
		goto out;
	}'''
new_ws = '''	ret = rpmh_write_batch(voter->dev, RPMH_WAKE_ONLY_STATE, cmds, commit_idx);
	w09e.wake_ret = ret;
	if (ret) {
		pr_err("Error sending WAKE RPMH requests (%d)\\n", ret);
		goto out;
	}

	tcs_list_gen(voter, QCOM_ICC_BUCKET_SLEEP, cmds, commit_idx);

	ret = rpmh_write_batch(voter->dev, RPMH_SLEEP_STATE, cmds, commit_idx);
	w09e.sleep_ret = ret;
	if (ret) {
		pr_err("Error sending SLEEP RPMH requests (%d)\\n", ret);
		goto out;
	}'''
assert s.count(old_ws) == 1
s = s.replace(old_ws, new_ws, 1)

old_out = '''out:
	list_for_each_entry_safe(bcm, bcm_tmp, &voter->commit_list, list)
		list_del_init(&bcm->list);

	mutex_unlock(&voter->lock);
	return ret;'''
new_out = '''out:
	spin_lock_irqsave(&w09b_bcm_lock, w09f);
	if (w09e.mc0_y)
		w09b_mc0_y = w09e.mc0_y;
	if (w09e.sh0_y)
		w09b_sh0_y = w09e.sh0_y;
	if (w09e.n_bcms) {
		w09b_seq++;
		if (w09e.t_ms >= 800 && w09e.t_ms <= 2350 && w09b_win_n < W09B_WIN_N &&
		    (w09e.amc_ret || w09e.wake_ret || w09e.sleep_ret ||
		     w09e.mc0_y || w09e.sh0_y || w09e.acv_y))
			w09b_win[w09b_win_n++] = w09e;
	}
	spin_unlock_irqrestore(&w09b_bcm_lock, w09f);
	list_for_each_entry_safe(bcm, bcm_tmp, &voter->commit_list, list)
		list_del_init(&bcm->list);

	mutex_unlock(&voter->lock);
	return ret;'''
assert s.count(old_out) == 1
s = s.replace(old_out, new_out, 1)
open(p, 'w').write(s)

def add_snap(path, anchor, tag, before=False):
    s = open(path).read()
    assert s.count(anchor) == 1, f'anchor mismatch in {path}: {anchor!r}'
    hook = f'\t{{\n\t\textern void w09b_snap(const char *tag);\n\t\tw09b_snap("{tag}");\n\t}}\n'
    rep = (hook + anchor) if before else (anchor + hook)
    open(path, 'w').write(s.replace(anchor, rep, 1))

# 2) qcom-cpufreq-hw.c
add_snap(sys.argv[2], '\telse\n\t\tdev_dbg(dev, "QCOM CPUFreq HW driver initialized\\n");\n', 'post_cpufreq', before=False)
# 3) init/initramfs.c
add_snap(sys.argv[3], '\tinitrd_start = 0;\n\tinitrd_end = 0;\n\n\tinit_flush_fput();\n', 'post_initrd', before=False)
# 4) ufs-qcom.c: after MODE_MAX icc_set_bw AND end of ufs_qcom_init
add_snap(sys.argv[4], '\tif (ret < 0)\n\t\treturn dev_err_probe(dev, ret, "failed to set bandwidth request\\n");\n', 'ufs_icc', before=False)
add_snap(sys.argv[4], '\tif (drvdata && drvdata->no_phy_retention)\n\t\thba->spm_lvl = UFS_PM_LVL_5;\n\n', 'ufs_post', before=False)
# 5) pcie-qcom.c: before and after dw_pcie_host_init + after qcom_pcie_icc_opp_update
add_snap(sys.argv[5], '\tret = dw_pcie_host_init(pp);\n', 'pcie_pre_host', before=True)
add_snap(sys.argv[5], '\tqcom_pcie_icc_opp_update(pcie);\n\n\tif (pcie->mhi)\n', 'pcie_post_host', before=True)
add_snap(sys.argv[5], '\tqcom_pcie_icc_opp_update(pcie);\n\n\tif (pcie->mhi)\n', 'pcie_post_icc', before=False)
# 6) drivers/pmdomain/core.c: after genpd_queue_power_off_work loop? Before mutex_unlock
add_snap(sys.argv[6], '\tpr_info("genpd: Disabling unused power domains\\n");\n', 'genpd_pre', before=True)
# 7) init/main.c
add_snap(sys.argv[7], '\tif (ramdisk_execute_command) {\n\t\tret = run_init_process(ramdisk_execute_command);\n', 'pre_init', before=True)

# 8) kernel/reboot.c: 6 MiB (> 4 MiB L3) cross-core consistent snapshot + vold/apexd dump
p = sys.argv[8]
s = open(p).read()
inc_anchor = '#include <linux/kmsg_dump.h>\n'
inc_rep = (
    inc_anchor +
    '#include <linux/blkdev.h>\n'
    '#include <linux/cpufreq.h>\n'
    '#include <linux/debugfs.h>\n'
    '#include <linux/device/class.h>\n'
    '#include <linux/fs.h>\n'
    '#include <linux/io.h>\n'
    '#include <linux/ktime.h>\n'
    '#include <linux/seq_file.h>\n'
    '#include <linux/spinlock.h>\n'
    '#include <linux/vmalloc.h>\n'
)
assert s.count(inc_anchor) == 1
s = s.replace(inc_anchor, inc_rep, 1)

fn_anchor = 'void kernel_restart(char *cmd)\n{\n'
fn_rep = r'''extern void w09b_bcm_summary(u32 *seq, u64 *mc0_y, u64 *sh0_y);
extern void w09b_bcm_dump(struct seq_file *m);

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

static noinline u64 w09b_read_sum(const u64 *p, size_t nwords)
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

static noinline void w09b_write_pat(u64 *p, size_t nwords, u64 seed)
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

#define W09B_SNAP_N 16
#define W09B_SZ (6U * 1024U * 1024U)
struct w09b_rec {
	char tag[16];
	u64 t_ms, wr_us, rd_us;
	int cpu;
	u32 bcm_seq;
	u64 mc0_y, sh0_y;
	u32 l3_ps, c7_ps, c7_ds;
};
static DEFINE_SPINLOCK(w09b_lock);
static struct w09b_rec w09b_recs[W09B_SNAP_N];
static int w09b_n;

void w09b_snap(const char *tag);
void w09b_snap(const char *tag)
{
	struct w09b_rec r = {};
	void __iomem *mm;
	void *buf;
	u64 t0, dummy;
	unsigned long flags;

	strscpy(r.tag, tag, sizeof(r.tag));
	r.t_ms = ktime_get_boottime_ns() / 1000000ULL;
	r.cpu = raw_smp_processor_id();
	w09b_bcm_summary(&r.bcm_seq, &r.mc0_y, &r.sh0_y);

	mm = ioremap(0x18590000ULL, 0x4000);
	if (mm) {
		r.l3_ps = readl_relaxed(mm + 0x0320);
		r.c7_ds = readl_relaxed(mm + 0x3020);
		r.c7_ps = readl_relaxed(mm + 0x3320);
		iounmap(mm);
	}

	buf = vmalloc(W09B_SZ);
	if (buf) {
		/* Fault in first */
		w09b_write_pat(buf, W09B_SZ / 8U, 0x123456789abcdef0ULL);
		t0 = ktime_get_ns();
		w09b_write_pat(buf, W09B_SZ / 8U, 0x5a5aa5a511223344ULL);
		r.wr_us = (ktime_get_ns() - t0) / 1000ULL;
		t0 = ktime_get_ns();
		dummy = w09b_read_sum(buf, W09B_SZ / 8U);
		r.rd_us = (ktime_get_ns() - t0) / 1000ULL;
		asm volatile("" :: "r"(dummy));
		vfree(buf);
	}
	spin_lock_irqsave(&w09b_lock, flags);
	if (w09b_n < W09B_SNAP_N)
		w09b_recs[w09b_n++] = r;
	spin_unlock_irqrestore(&w09b_lock, flags);

	pr_emerg("W09B_SNAP[%s] t=%llums cpu=%d wr6m=%lluus rd6m=%lluus l3=0x%x c7=0x%x/0x%x bcm=%u mc0y=%llu sh0y=%llu\n",
		 r.tag, (unsigned long long)r.t_ms, r.cpu,
		 (unsigned long long)r.wr_us, (unsigned long long)r.rd_us,
		 r.l3_ps, r.c7_ps, r.c7_ds, r.bcm_seq,
		 (unsigned long long)r.mc0_y, (unsigned long long)r.sh0_y);
}

static int __init w09b_late_init(void)
{
	w09b_snap("late");
	return 0;
}
late_initcall(w09b_late_init);

static int w09_pb_show(struct seq_file *m, void *v)
{
	int i;

	w09b_snap("live");
	for (i = 0; i < w09b_n; i++) {
		const struct w09b_rec *r = &w09b_recs[i];

		seq_printf(m, "W09B_SNAP[%s] t=%llums cpu=%d wr6m=%lluus rd6m=%lluus l3=0x%x bcm=%u mc0y=%llu sh0y=%llu\n",
			   r->tag, (unsigned long long)r->t_ms, r->cpu,
			   (unsigned long long)r->wr_us, (unsigned long long)r->rd_us,
			   r->l3_ps, r->bcm_seq,
			   (unsigned long long)r->mc0_y, (unsigned long long)r->sh0_y);
	}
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

static void w08_dump_fail_kmsg(const char *cmd)
{
	w08_write_sde54(cmd, "pre");
	w09b_snap("fail");
	w09b_bcm_dump(NULL);
	w08_write_sde54(cmd, "post");
}

void kernel_restart(char *cmd)
{
	if (cmd && (strstr(cmd, "apexd") || strstr(cmd, "vold")))
		w08_dump_fail_kmsg(cmd);
'''
assert s.count(fn_anchor) == 1
s = s.replace(fn_anchor, fn_rep, 1)
open(p, 'w').write(s)
PY

cat > "$W/mnt/build/w09bisect_make.sh" <<'EOF'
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
    drivers/interconnect/qcom/bcm-voter.o \
    drivers/cpufreq/qcom-cpufreq-hw.o \
    init/initramfs.o \
    drivers/ufs/host/ufs-qcom.o \
    drivers/pci/controller/dwc/pcie-qcom.o \
    drivers/pmdomain/core.o \
    init/main.o kernel/reboot.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w09bisect-kernel-id
echo W09BISECT_BUILT
EOF
chmod +x "$W/mnt/build/w09bisect_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w09bisect_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -60 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w09bisect-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W09BISECT_KBUILD_DONE
