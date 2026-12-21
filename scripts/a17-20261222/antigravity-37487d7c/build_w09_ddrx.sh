#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
DIAG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w09ddrx-build"
mkdir -p "$OUT"
W=/var/tmp/w09ddrx-$$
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
           "$W/mnt/build/src/drivers/interconnect/qcom/bcm-voter.c" \
           "$W/mnt/build/src/init/main.c" \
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

# 2) drivers/interconnect/qcom/bcm-voter.c: ring buffer of last 64 commits + MC0/SH0/ACV votes & rpmh ret
p = sys.argv[2]
s = open(p).read()
inc_b = '#include <linux/platform_device.h>\n'
assert s.count(inc_b) == 1, 'bcm-voter inc anchor'
s = s.replace(inc_b, inc_b + '#include <linux/ktime.h>\n#include <linux/seq_file.h>\n#include <linux/spinlock.h>\n', 1)

rec_anchor = 'static DEFINE_MUTEX(bcm_voter_lock);\n'
rec_code = r'''static DEFINE_MUTEX(bcm_voter_lock);

#define W09X_BCM_LOG_N 64
struct w09x_bcm_ent {
	u64 t_ms;
	int amc_ret;
	int wake_ret;
	int sleep_ret;
	int n_bcms;
	u64 mc0_x, mc0_y;
	u64 sh0_x, sh0_y;
	u64 acv_x, acv_y;
	char first[12];
	char vname[16];
};
static DEFINE_SPINLOCK(w09x_bcm_lock);
static struct w09x_bcm_ent w09x_bcm_ring[W09X_BCM_LOG_N];
static u32 w09x_bcm_seq;
static u64 w09x_last_mc0_x, w09x_last_mc0_y;
static u64 w09x_last_sh0_x, w09x_last_sh0_y;
static u64 w09x_last_acv_x, w09x_last_acv_y;

void w09x_bcm_summary(u32 *seq, u64 *mc0_x, u64 *mc0_y, u64 *sh0_x, u64 *sh0_y, u64 *acv_x, u64 *acv_y);
void w09x_bcm_summary(u32 *seq, u64 *mc0_x, u64 *mc0_y, u64 *sh0_x, u64 *sh0_y, u64 *acv_x, u64 *acv_y)
{
	unsigned long flags;

	spin_lock_irqsave(&w09x_bcm_lock, flags);
	*seq = w09x_bcm_seq;
	*mc0_x = w09x_last_mc0_x;
	*mc0_y = w09x_last_mc0_y;
	*sh0_x = w09x_last_sh0_x;
	*sh0_y = w09x_last_sh0_y;
	*acv_x = w09x_last_acv_x;
	*acv_y = w09x_last_acv_y;
	spin_unlock_irqrestore(&w09x_bcm_lock, flags);
}

void w09x_bcm_dump(struct seq_file *m);
void w09x_bcm_dump(struct seq_file *m)
{
	unsigned long flags;
	u32 total, start, i;
	static struct w09x_bcm_ent snap[W09X_BCM_LOG_N];

	spin_lock_irqsave(&w09x_bcm_lock, flags);
	total = w09x_bcm_seq;
	memcpy(snap, w09x_bcm_ring, sizeof(snap));
	spin_unlock_irqrestore(&w09x_bcm_lock, flags);

	start = total > 40 ? total - 40 : 0;
	pr_emerg("W09X_BCM_HDR total=%u mc0=%llu/%llu sh0=%llu/%llu acv=%llu/%llu\n",
		 total, (unsigned long long)w09x_last_mc0_x, (unsigned long long)w09x_last_mc0_y,
		 (unsigned long long)w09x_last_sh0_x, (unsigned long long)w09x_last_sh0_y,
		 (unsigned long long)w09x_last_acv_x, (unsigned long long)w09x_last_acv_y);
	if (m)
		seq_printf(m, "W09X_BCM_HDR total=%u mc0=%llu/%llu sh0=%llu/%llu acv=%llu/%llu\n",
			   total, (unsigned long long)w09x_last_mc0_x, (unsigned long long)w09x_last_mc0_y,
			   (unsigned long long)w09x_last_sh0_x, (unsigned long long)w09x_last_sh0_y,
			   (unsigned long long)w09x_last_acv_x, (unsigned long long)w09x_last_acv_y);
	for (i = start; i < total; i++) {
		const struct w09x_bcm_ent *e = &snap[i % W09X_BCM_LOG_N];

		pr_emerg("W09X_BCM[%u] t=%llums v=%s n=%d f=%s ret=%d/%d/%d mc0=%llu/%llu sh0=%llu/%llu acv=%llu/%llu\n",
			 i, (unsigned long long)e->t_ms, e->vname, e->n_bcms, e->first,
			 e->amc_ret, e->wake_ret, e->sleep_ret,
			 (unsigned long long)e->mc0_x, (unsigned long long)e->mc0_y,
			 (unsigned long long)e->sh0_x, (unsigned long long)e->sh0_y,
			 (unsigned long long)e->acv_x, (unsigned long long)e->acv_y);
		if (m && i >= (total > 12 ? total - 12 : 0))
			seq_printf(m, "W09X_BCM[%u] t=%llums v=%s n=%d f=%s ret=%d/%d/%d mc0=%llu/%llu sh0=%llu/%llu acv=%llu/%llu\n",
				   i, (unsigned long long)e->t_ms, e->vname, e->n_bcms, e->first,
				   e->amc_ret, e->wake_ret, e->sleep_ret,
				   (unsigned long long)e->mc0_x, (unsigned long long)e->mc0_y,
				   (unsigned long long)e->sh0_x, (unsigned long long)e->sh0_y,
				   (unsigned long long)e->acv_x, (unsigned long long)e->acv_y);
	}
}
'''
assert s.count(rec_anchor) == 1, 'bcm-voter lock anchor'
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
new_commit = '''	struct w09x_bcm_ent w09e = {};
	unsigned long w09f;
	int ret = 0;

	if (!voter)
		return 0;

	w09e.t_ms = ktime_get_boottime_ns() / 1000000ULL;
	strscpy(w09e.vname, dev_name(voter->dev), sizeof(w09e.vname));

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
assert s.count(old_commit) == 1, 'bcm-voter commit head anchor'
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
assert s.count(old_amc) == 1, 'bcm-voter amc anchor'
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
assert s.count(old_ws) == 1, 'bcm-voter ws anchor'
s = s.replace(old_ws, new_ws, 1)

old_out = '''out:
	list_for_each_entry_safe(bcm, bcm_tmp, &voter->commit_list, list)
		list_del_init(&bcm->list);

	mutex_unlock(&voter->lock);
	return ret;'''
new_out = '''out:
	spin_lock_irqsave(&w09x_bcm_lock, w09f);
	if (w09e.mc0_x || w09e.mc0_y) {
		w09x_last_mc0_x = w09e.mc0_x;
		w09x_last_mc0_y = w09e.mc0_y;
	}
	if (w09e.sh0_x || w09e.sh0_y) {
		w09x_last_sh0_x = w09e.sh0_x;
		w09x_last_sh0_y = w09e.sh0_y;
	}
	if (w09e.acv_x || w09e.acv_y) {
		w09x_last_acv_x = w09e.acv_x;
		w09x_last_acv_y = w09e.acv_y;
	}
	if (w09e.n_bcms) {
		w09x_bcm_ring[w09x_bcm_seq % W09X_BCM_LOG_N] = w09e;
		w09x_bcm_seq++;
	}
	spin_unlock_irqrestore(&w09x_bcm_lock, w09f);
	if (ret)
		pr_emerg("W09X_BCM_ERR t=%llums v=%s f=%s ret=%d/%d/%d\\n",
			 (unsigned long long)w09e.t_ms, w09e.vname, w09e.first,
			 w09e.amc_ret, w09e.wake_ret, w09e.sleep_ret);

	list_for_each_entry_safe(bcm, bcm_tmp, &voter->commit_list, list)
		list_del_init(&bcm->list);

	mutex_unlock(&voter->lock);
	return ret;'''
assert s.count(old_out) == 1, 'bcm-voter out anchor'
s = s.replace(old_out, new_out, 1)
open(p, 'w').write(s)

# 3) init/main.c: call w09x_snap("pre_init") right before run_init_process(ramdisk_execute_command)
p = sys.argv[3]
s = open(p).read()
im_anchor = '\tif (ramdisk_execute_command) {\n\t\tret = run_init_process(ramdisk_execute_command);\n'
im_rep = (
    '\t{\n'
    '\t\textern void w09x_snap(const char *tag);\n'
    '\t\tw09x_snap("pre_init");\n'
    '\t}\n'
    '\tif (ramdisk_execute_command) {\n'
    '\t\tret = run_init_process(ramdisk_execute_command);\n'
)
assert s.count(im_anchor) == 1, 'init/main.c anchor'
s = s.replace(im_anchor, im_rep, 1)
open(p, 'w').write(s)

# 4) kernel/reboot.c: W09-DDRX snapshots + MSG_RAM ddr_stats + non-hoisted BW/rd/wr/stride/chase/memtest + BCM dump
p = sys.argv[4]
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
extern void w09x_bcm_summary(u32 *seq, u64 *mc0_x, u64 *mc0_y, u64 *sh0_x, u64 *sh0_y,
			     u64 *acv_x, u64 *acv_y);
extern void w09x_bcm_dump(struct seq_file *m);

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

struct w09x_ddr_ent {
	u32 name;
	u32 count;
	u64 dur;
};

static void w09x_dump_ddr_stats(const char *tag, struct seq_file *m)
{
	void __iomem *mm;
	u32 magic, n, i;
	u32 aosd_c = 0, cxsd_c = 0, ddr_c = 0;

	mm = ioremap(0x0c3f0000ULL, 0x400);
	if (!mm)
		return;
	/* sleep stats at +0x48: 3 entries x 32 bytes (type, count, last_en, last_ex, acc) */
	aosd_c = readl_relaxed(mm + 0x48 + 4);
	cxsd_c = readl_relaxed(mm + 0x48 + 32 + 4);
	ddr_c = readl_relaxed(mm + 0x48 + 64 + 4);
	magic = readl_relaxed(mm + 0xb8);
	n = readl_relaxed(mm + 0xbc);
	pr_emerg("W09X_DDRSTAT[%s] magic=0x%x n=%u aosd=%u cxsd=%u ddr=%u\n",
		 tag, magic, n, aosd_c, cxsd_c, ddr_c);
	if (m)
		seq_printf(m, "W09X_DDRSTAT[%s] magic=0x%x n=%u aosd=%u cxsd=%u ddr=%u\n",
			   tag, magic, n, aosd_c, cxsd_c, ddr_c);
	if (magic == 0xA1157A75U && n <= 20U) {
		for (i = 0; i < n; i++) {
			struct w09x_ddr_ent e;

			memcpy_fromio(&e, mm + 0xc0 + i * sizeof(e), sizeof(e));
			if (((e.name >> 8) & 0xffU) == 1U && e.count) {
				u32 freq = e.name >> 16;
				u32 cp = e.name & 0x1fU;

				pr_emerg("W09X_DDRF[%s] %uMHz cp=%u cnt=%u dur=%llu\n",
					 tag, freq, cp, e.count, (unsigned long long)e.dur);
				if (m)
					seq_printf(m, "W09X_DDRF[%s] %uMHz cp=%u cnt=%u dur=%llu\n",
						   tag, freq, cp, e.count, (unsigned long long)e.dur);
			}
		}
	}
	iounmap(mm);
}

static noinline u64 w09x_read_sum(const u64 *p, size_t nwords)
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

static noinline void w09x_write_pat(u64 *p, size_t nwords, u64 seed)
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

struct w09x_snap_rec {
	char tag[16];
	u64 t_ms;
	int cpu;
	u64 wr2m_us;
	u64 rd2m_us;
	u64 csum;
	u32 ddr_magic;
	u32 ddr_cnt_sum;
	u32 ddr_last_mhz;
	u32 l3_ps;
	u32 bcm_seq;
	u64 mc0_y, sh0_y;
};
static struct w09x_snap_rec w09x_snaps[8];
static int w09x_snap_n;

void w09x_snap(const char *tag);
void w09x_snap(const char *tag)
{
	struct w09x_snap_rec r = {};
	void __iomem *mm;
	void *buf;
	u64 t0, dummy, mc0_x = 0, mc0_y = 0, sh0_x = 0, sh0_y = 0, acv_x = 0, acv_y = 0;
	u32 i, n;

	strscpy(r.tag, tag, sizeof(r.tag));
	r.t_ms = ktime_get_boottime_ns() / 1000000ULL;
	r.cpu = raw_smp_processor_id();
	w09x_bcm_summary(&r.bcm_seq, &mc0_x, &mc0_y, &sh0_x, &sh0_y, &acv_x, &acv_y);
	r.mc0_y = mc0_y;
	r.sh0_y = sh0_y;

	mm = ioremap(0x0c3f00b8ULL, 0x160);
	if (mm) {
		r.ddr_magic = readl_relaxed(mm);
		n = readl_relaxed(mm + 4);
		if (r.ddr_magic == 0xA1157A75U && n <= 20U) {
			for (i = 0; i < n; i++) {
				u32 name = readl_relaxed(mm + 8 + i * 16);
				u32 cnt = readl_relaxed(mm + 12 + i * 16);

				if (((name >> 8) & 0xffU) == 1U && cnt) {
					r.ddr_cnt_sum += cnt;
					r.ddr_last_mhz = name >> 16;
				}
			}
		}
		iounmap(mm);
	}
	mm = ioremap(0x18590320ULL, 0x10);
	if (mm) {
		r.l3_ps = readl_relaxed(mm);
		iounmap(mm);
	}

	buf = vmalloc(2U * 1024U * 1024U);
	if (buf) {
		t0 = ktime_get_ns();
		w09x_write_pat(buf, (2U * 1024U * 1024U) / 8U, 0x5a5aa5a512345678ULL);
		r.wr2m_us = (ktime_get_ns() - t0) / 1000ULL;

		t0 = ktime_get_ns();
		dummy = w09x_read_sum(buf, (2U * 1024U * 1024U) / 8U);
		r.rd2m_us = (ktime_get_ns() - t0) / 1000ULL;
		r.csum = dummy;
		vfree(buf);
	}
	if (w09x_snap_n < 8)
		w09x_snaps[w09x_snap_n++] = r;
	pr_emerg("W09X_SNAP[%s] t=%llums cpu=%d wr2m=%lluus rd2m=%lluus ddr=%uM/cnt=%u/m=0x%x l3=0x%x bcm=%u mc0y=%llu sh0y=%llu\n",
		 r.tag, (unsigned long long)r.t_ms, r.cpu,
		 (unsigned long long)r.wr2m_us, (unsigned long long)r.rd2m_us,
		 r.ddr_last_mhz, r.ddr_cnt_sum, r.ddr_magic, r.l3_ps,
		 r.bcm_seq, (unsigned long long)r.mc0_y, (unsigned long long)r.sh0_y);
}

static int __init w09x_subsys_init(void)
{
	w09x_snap("subsys");
	return 0;
}
subsys_initcall(w09x_subsys_init);

static int __init w09x_late_init(void)
{
	w09x_snap("late");
	return 0;
}
late_initcall(w09x_late_init);

static void w09_run_pb(const char *tag, struct seq_file *m)
{
	u64 t0, t1, acc = 0, sctlr = 0, cntfrq = 0, csum = 0;
	u64 add_us, l1_us = 0, l3_us = 0, wr_us = 0, rd_us = 0, cp_us = 0;
	u64 stride_us = 0, chase_us = 0, tlbi_us = 0;
	u64 sc = 0, s10 = 0, s100 = 0, sto = 0, smax = 0, stot = 0;
	u32 l3_ps = 0, c0_ps = 0, c0_ds = 0, c4_ps = 0, c4_ds = 0, c7_ps = 0, c7_ds = 0;
	u32 gfsr = 0, gfar_lo = 0, gfar_hi = 0;
	u32 mt_errs = 0, mt_first_off = 0, mt_got = 0, mt_exp = 0;
	void *a = NULL, *b = NULL, *tp = NULL;
	void __iomem *mm;
	unsigned int i;
	int cur = raw_smp_processor_id();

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
		u32 *mt = b;
		u32 mask = (4U * 1024U * 1024U) - 1U;
		u32 idx = 0;

		/* Fault in pages */
		w09x_write_pat(a, (32U * 1024U * 1024U) / 8U, 0x5a5a5a5a5a5a5a5aULL);
		w09x_write_pat(b, (32U * 1024U * 1024U) / 8U, 0xa5a5a5a5a5a5a5a5ULL);

		/* L1: 16 KiB read x 2048 = 32 MiB */
		t0 = ktime_get_ns();
		for (i = 0; i < 2048U; i++)
			csum ^= w09x_read_sum(a, (16U * 1024U) / 8U);
		l1_us = (ktime_get_ns() - t0) / 1000ULL;

		/* L2/L3: 512 KiB read x 64 = 32 MiB */
		t0 = ktime_get_ns();
		for (i = 0; i < 64U; i++)
			csum ^= w09x_read_sum(a, (512U * 1024U) / 8U);
		l3_us = (ktime_get_ns() - t0) / 1000ULL;

		/* DDR 32M pure write */
		t0 = ktime_get_ns();
		w09x_write_pat(a, (32U * 1024U * 1024U) / 8U, 0x1122334455667788ULL);
		wr_us = (ktime_get_ns() - t0) / 1000ULL;

		/* DDR 32M pure read */
		t0 = ktime_get_ns();
		csum ^= w09x_read_sum(a, (32U * 1024U * 1024U) / 8U);
		rd_us = (ktime_get_ns() - t0) / 1000ULL;

		/* DDR 32M memcpy (32M R + 32M W = 64 MiB traffic) */
		t0 = ktime_get_ns();
		memcpy(b, a, 32U * 1024U * 1024U);
		asm volatile("" ::: "memory");
		csum ^= READ_ONCE(((u64 *)b)[0]) ^ READ_ONCE(((u64 *)b)[(32U * 1024U * 1024U) / 8U - 1U]);
		cp_us = (ktime_get_ns() - t0) / 1000ULL;

		/* Stride-64B sequential 1M loads across 32 MiB (wraps every 512K) */
		t0 = ktime_get_ns();
		for (i = 0; i < 1000000U; i++)
			csum ^= READ_ONCE(tab[(i * 16U) & ((8U * 1024U * 1024U) - 1U)]);
		stride_us = (ktime_get_ns() - t0) / 1000ULL;

		/* 4 MiB CPU<->DDR memtest */
		for (i = 0; i < 1024U * 1024U; i++)
			WRITE_ONCE(mt[i], i * 0x9e3779b1U ^ 0x5a5aa5a5U);
		dsb(sy);
		for (i = 0; i < 1024U * 1024U; i++) {
			u32 exp = i * 0x9e3779b1U ^ 0x5a5aa5a5U;
			u32 got = READ_ONCE(mt[i]);

			if (got != exp) {
				if (!mt_errs) {
					mt_first_off = i * 4U;
					mt_got = got;
					mt_exp = exp;
				}
				mt_errs++;
			}
		}

		/* Full-period LCG random pointer chase across 16 MiB (4M u32 nodes), 1M hops */
		for (i = 0; i <= mask; i++)
			tab[i] = (i * 1664525U + 1013904223U) & mask;
		t0 = ktime_get_ns();
		for (i = 0; i < 1000000U; i++)
			idx = READ_ONCE(tab[idx]);
		chase_us = (ktime_get_ns() - t0) / 1000ULL;
		csum ^= idx;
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

	pr_emerg("W09X_PB[%s] cpu=%d c0=%u c4=%u c7=%u sctlr=0x%llx cntfrq=%llu csum=0x%llx\n",
		 tag, cur, cpufreq_quick_get(0), cpufreq_quick_get(4), cpufreq_quick_get(7),
		 (unsigned long long)sctlr, (unsigned long long)cntfrq, (unsigned long long)csum);
	pr_emerg("W09X_BW[%s] add5m=%llu l1_rd32m=%llu l3_rd32m=%llu ddr_wr32m=%llu ddr_rd32m=%llu ddr_cp32m=%llu stride64_1m=%llu chase1m=%llu tlbi1k=%llu\n",
		 tag, (unsigned long long)add_us, (unsigned long long)l1_us,
		 (unsigned long long)l3_us, (unsigned long long)wr_us,
		 (unsigned long long)rd_us, (unsigned long long)cp_us,
		 (unsigned long long)stride_us, (unsigned long long)chase_us,
		 (unsigned long long)tlbi_us);
	pr_emerg("W09X_MEMTEST[%s] errs=%u first_off=0x%x got=0x%x exp=0x%x\n",
		 tag, mt_errs, mt_first_off, mt_got, mt_exp);
	pr_emerg("W09X_SMMU[%s] calls=%llu slow10=%llu slow100=%llu to=%llu max_us=%llu tot_us=%llu gfsr=0x%x gfar=0x%x%08x\n",
		 tag, (unsigned long long)sc, (unsigned long long)s10,
		 (unsigned long long)s100, (unsigned long long)sto,
		 (unsigned long long)smax, (unsigned long long)stot,
		 gfsr, gfar_hi, gfar_lo);
	pr_emerg("W09X_EPSS[%s] l3_ps=0x%x c0_ps=0x%x/ds=0x%x c4_ps=0x%x/ds=0x%x c7_ps=0x%x/ds=0x%x\n",
		 tag, l3_ps, c0_ps, c0_ds, c4_ps, c4_ds, c7_ps, c7_ds);
	w09x_dump_ddr_stats(tag, m);
	w09x_bcm_dump(m);

	if (m) {
		seq_printf(m, "W09X_PB[%s] cpu=%d c0=%u c4=%u c7=%u csum=0x%llx\n",
			   tag, cur, cpufreq_quick_get(0), cpufreq_quick_get(4), cpufreq_quick_get(7),
			   (unsigned long long)csum);
		seq_printf(m, "W09X_BW[%s] add5m=%llu l1_rd32m=%llu l3_rd32m=%llu ddr_wr32m=%llu ddr_rd32m=%llu ddr_cp32m=%llu stride64_1m=%llu chase1m=%llu tlbi1k=%llu\n",
			   tag, (unsigned long long)add_us, (unsigned long long)l1_us,
			   (unsigned long long)l3_us, (unsigned long long)wr_us,
			   (unsigned long long)rd_us, (unsigned long long)cp_us,
			   (unsigned long long)stride_us, (unsigned long long)chase_us,
			   (unsigned long long)tlbi_us);
		seq_printf(m, "W09X_MEMTEST[%s] errs=%u first_off=0x%x got=0x%x exp=0x%x\n",
			   tag, mt_errs, mt_first_off, mt_got, mt_exp);
		seq_printf(m, "W09X_SMMU[%s] calls=%llu slow10=%llu slow100=%llu to=%llu max_us=%llu tot_us=%llu gfsr=0x%x\n",
			   tag, (unsigned long long)sc, (unsigned long long)s10,
			   (unsigned long long)s100, (unsigned long long)sto,
			   (unsigned long long)smax, (unsigned long long)stot, gfsr);
		seq_printf(m, "W09X_EPSS[%s] l3_ps=0x%x c0_ps=0x%x/ds=0x%x c4_ps=0x%x/ds=0x%x c7_ps=0x%x/ds=0x%x\n",
			   tag, l3_ps, c0_ps, c0_ds, c4_ps, c4_ds, c7_ps, c7_ds);
		for (i = 0; i < (unsigned int)w09x_snap_n; i++) {
			const struct w09x_snap_rec *r = &w09x_snaps[i];

			seq_printf(m, "W09X_SNAP[%s] t=%llums cpu=%d wr2m=%lluus rd2m=%lluus ddr=%uM/cnt=%u l3=0x%x bcm=%u mc0y=%llu sh0y=%llu\n",
				   r->tag, (unsigned long long)r->t_ms, r->cpu,
				   (unsigned long long)r->wr2m_us, (unsigned long long)r->rd2m_us,
				   r->ddr_last_mhz, r->ddr_cnt_sum, r->l3_ps,
				   r->bcm_seq, (unsigned long long)r->mc0_y, (unsigned long long)r->sh0_y);
		}
	}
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
	w09x_snap("apexd");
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

# 5) fs/erofs/decompressor.c
p = sys.argv[5]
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

# 6) fs/erofs/inode.c
p = sys.argv[6]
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

cat > "$W/mnt/build/w09ddrx_make.sh" <<'EOF'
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
    drivers/interconnect/qcom/bcm-voter.o \
    init/main.o kernel/reboot.o fs/erofs/decompressor.o fs/erofs/inode.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w09ddrx-kernel-id
echo W09DDRX_BUILT
EOF
chmod +x "$W/mnt/build/w09ddrx_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w09ddrx_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -60 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w09ddrx-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W09DDRX_KBUILD_DONE
