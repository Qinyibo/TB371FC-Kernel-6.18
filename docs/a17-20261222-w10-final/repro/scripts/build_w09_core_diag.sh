#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=<BASE_OVERLAY_GRAPH>
N=<ACK_BUILD_ROOT>
DIAG=<PROJECT_ROOT>/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w09corediag-build"
mkdir -p "$OUT"
W=/var/tmp/w09corediag-$$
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
           "$W/mnt/build/src/drivers/clk/qcom/clk-alpha-pll.c" \
           "$W/mnt/build/src/drivers/clk/qcom/clk-rcg2.c" \
           "$W/mnt/build/src/drivers/clk/qcom/clk-branch.c" \
           "$W/mnt/build/src/kernel/reboot.c" <<'PY'
import sys

def rep1(path, anchor, repl):
    s = open(path).read()
    assert s.count(anchor) == 1, f'anchor mismatch in {path}: {anchor!r}'
    open(path, 'w').write(s.replace(anchor, repl, 1))

# 1) msm_mdss.c: arm lockless w09c capture around clk_enable("core")
rep1(sys.argv[1],
     '\tret = clk_bulk_prepare_enable(msm_mdss->num_clocks, msm_mdss->clocks);\n'
     '\tif (ret) {\n'
     '\t\tdev_err(msm_mdss->dev, "clock enable failed, ret:%d\\n", ret);\n'
     '\t\treturn ret;\n'
     '\t}\n',
     '\t{\n'
     '\t\textern void w09p_snap(const char *tag);\n'
     '\t\textern void w09c_begin(void);\n'
     '\t\textern void w09c_end_dump(void);\n'
     '\t\tret = 0;\n'
     '\t\tfor (i = 0; i < msm_mdss->num_clocks; i++) {\n'
     '\t\t\tbool is_core = !strcmp(msm_mdss->clocks[i].id, "core");\n'
     '\t\t\tret = clk_prepare(msm_mdss->clocks[i].clk);\n'
     '\t\t\tif (ret)\n'
     '\t\t\t\tbreak;\n'
     '\t\t\tif (is_core) {\n'
     '\t\t\t\tw09p_snap("pre_en_core");\n'
     '\t\t\t\tw09c_begin();\n'
     '\t\t\t}\n'
     '\t\t\tret = clk_enable(msm_mdss->clocks[i].clk);\n'
     '\t\t\tif (is_core) {\n'
     '\t\t\t\tw09c_end_dump();\n'
     '\t\t\t\tw09p_snap("post_en_core");\n'
     '\t\t\t}\n'
     '\t\t\tif (ret) {\n'
     '\t\t\t\tclk_unprepare(msm_mdss->clocks[i].clk);\n'
     '\t\t\t\tbreak;\n'
     '\t\t\t}\n'
     '\t\t}\n'
     '\t\tif (ret) {\n'
     '\t\t\twhile (--i >= 0)\n'
     '\t\t\t\tclk_disable_unprepare(msm_mdss->clocks[i].clk);\n'
     '\t\t\tdev_err(msm_mdss->dev, "clock enable failed, ret:%d\\n", ret);\n'
     '\t\t\treturn ret;\n'
     '\t\t}\n'
     '\t}\n')

# 2) clk-alpha-pll.c: record PLL0 mode/opmode before & after clk_trion_pll_enable
p = sys.argv[2]
rep1(p,
     '\t/* Enable the global PLL outputs */\n'
     '\treturn regmap_update_bits(regmap, PLL_MODE(pll),\n'
     '\t\t\t\t PLL_OUTCTRL, PLL_OUTCTRL);\n',
     '\t/* Enable the global PLL outputs */\n'
     '\tret = regmap_update_bits(regmap, PLL_MODE(pll),\n'
     '\t\t\t\t PLL_OUTCTRL, PLL_OUTCTRL);\n'
     '\t{\n'
     '\t\textern bool w09c_arm;\n'
     '\t\textern void w09c_rec(const char *tag, u32 a, u32 b);\n'
     '\t\tif (w09c_arm && !strcmp(clk_hw_get_name(hw), "disp_cc_pll0")) {\n'
     '\t\t\tu32 m2 = 0;\n'
     '\t\t\tregmap_read(regmap, PLL_MODE(pll), &m2);\n'
     '\t\t\tw09c_rec("pll0_en", val, m2);\n'
     '\t\t}\n'
     '\t}\n'
     '\treturn ret;\n')
# also record pre-pll0 (right after regmap_read PLL_MODE inside clk_trion_pll_enable)
rep1(p,
     '\tstruct regmap *regmap = pll->clkr.regmap;\n\tu32 val;\n\tint ret;\n\n\tret = regmap_read(regmap, PLL_MODE(pll), &val);\n\tif (ret)\n\t\treturn ret;\n\n\t/* If in FSM mode, just vote for it */\n',
     '\tstruct regmap *regmap = pll->clkr.regmap;\n\tu32 val;\n\tint ret;\n\n\tret = regmap_read(regmap, PLL_MODE(pll), &val);\n\tif (ret)\n\t\treturn ret;\n'
     '\t{\n'
     '\t\textern bool w09c_arm;\n'
     '\t\textern void w09c_rec(const char *tag, u32 a, u32 b);\n'
     '\t\tif (w09c_arm && !strcmp(clk_hw_get_name(hw), "disp_cc_pll0"))\n'
     '\t\t\tw09c_rec("pll0_pre", val, 0);\n'
     '\t}\n'
     '\n\t/* If in FSM mode, just vote for it */\n')

# 3) clk-rcg2.c: record parked_cfg & cmd_rcgr in clk_rcg2_shared_enable
p = sys.argv[3]
rep1(p,
     '\t/* Write back the stored configuration corresponding to current rate */\n'
     '\tret = regmap_write(rcg->clkr.regmap, rcg->cmd_rcgr + CFG_REG, rcg->parked_cfg);\n',
     '\t{\n'
     '\t\textern bool w09c_arm;\n'
     '\t\textern void w09c_rec(const char *tag, u32 a, u32 b);\n'
     '\t\tif (w09c_arm && !strcmp(clk_hw_get_name(hw), "disp_cc_mdss_mdp_clk_src"))\n'
     '\t\t\tw09c_rec("rcg_pre", rcg->cmd_rcgr, rcg->parked_cfg);\n'
     '\t}\n'
     '\t/* Write back the stored configuration corresponding to current rate */\n'
     '\tret = regmap_write(rcg->clkr.regmap, rcg->cmd_rcgr + CFG_REG, rcg->parked_cfg);\n')
rep1(p,
     '\treturn clk_rcg2_clear_force_enable(hw);\n}\n\nstatic void clk_rcg2_shared_disable',
     '\tret = clk_rcg2_clear_force_enable(hw);\n'
     '\t{\n'
     '\t\textern bool w09c_arm;\n'
     '\t\textern void w09c_rec(const char *tag, u32 a, u32 b);\n'
     '\t\tif (w09c_arm && !strcmp(clk_hw_get_name(hw), "disp_cc_mdss_mdp_clk_src")) {\n'
     '\t\t\tu32 cv = 0;\n'
     '\t\t\tregmap_read(rcg->clkr.regmap, rcg->cmd_rcgr + CFG_REG, &cv);\n'
     '\t\t\tw09c_rec("rcg_post", rcg->parked_cfg, cv);\n'
     '\t\t}\n'
     '\t}\n'
     '\treturn ret;\n}\n\nstatic void clk_rcg2_shared_disable')

# 4) clk-branch.c: record CBCR before/after clk_branch2_enable for disp_cc_mdss_mdp_clk
p = sys.argv[4]
rep1(p,
     'static int clk_branch2_enable(struct clk_hw *hw)\n{\n\treturn clk_branch_toggle(hw, true, clk_branch2_check_halt);\n}\n',
     'static int clk_branch2_enable(struct clk_hw *hw)\n{\n'
     '\textern bool w09c_arm;\n'
     '\textern void w09c_rec(const char *tag, u32 a, u32 b);\n'
     '\tint ret;\n'
     '\tbool hit = w09c_arm && !strcmp(clk_hw_get_name(hw), "disp_cc_mdss_mdp_clk");\n'
     '\tu32 bv = 0, av = 0;\n'
     '\tstruct clk_branch *br = to_clk_branch(hw);\n'
     '\tif (hit) {\n'
     '\t\tregmap_read(br->clkr.regmap, br->clkr.enable_reg, &bv);\n'
     '\t\tw09c_rec("cbcr_pre", bv, br->clkr.enable_reg);\n'
     '\t}\n'
     '\tret = clk_branch_toggle(hw, true, clk_branch2_check_halt);\n'
     '\tif (hit) {\n'
     '\t\tregmap_read(br->clkr.regmap, br->clkr.enable_reg, &av);\n'
     '\t\tw09c_rec("cbcr_post", av, (u32)ret);\n'
     '\t}\n'
     '\treturn ret;\n}\n')

# 5) kernel/reboot.c: lockless w09c recorder + standard w09p_snap + sde54 dump
p = sys.argv[5]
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

bool w09c_arm;
struct w09c_ent {
	const char *tag;
	u64 t_us, wr_us, rd_us;
	u32 a, b;
};
static struct w09c_ent w09c_log[16];
static unsigned int w09c_n;

void w09c_begin(void);
void w09c_begin(void)
{
	w09c_n = 0;
	WRITE_ONCE(w09c_arm, true);
}

void w09c_rec(const char *tag, u32 a, u32 b);
void w09c_rec(const char *tag, u32 a, u32 b)
{
	u64 t0, wr_us = 0, rd_us = 0, dummy;
	unsigned int i = w09c_n;

	if (i >= 16 || !w09p_buf)
		return;
	w09c_n = i + 1;
	w09p_write_pat(w09p_buf, W09P_SZ / 8U, 0x123456789abcdef0ULL);
	t0 = ktime_get_ns();
	w09p_write_pat(w09p_buf, W09P_SZ / 8U, 0x5a5aa5a511223344ULL);
	wr_us = (ktime_get_ns() - t0) / 1000ULL;
	t0 = ktime_get_ns();
	dummy = w09p_read_sum(w09p_buf, W09P_SZ / 8U);
	rd_us = (ktime_get_ns() - t0) / 1000ULL;
	asm volatile("" :: "r"(dummy));

	w09c_log[i].tag = tag;
	w09c_log[i].t_us = ktime_get_boottime_ns() / 1000ULL;
	w09c_log[i].wr_us = wr_us;
	w09c_log[i].rd_us = rd_us;
	w09c_log[i].a = a;
	w09c_log[i].b = b;
}

void w09c_end_dump(void);
void w09c_end_dump(void)
{
	unsigned int i, n;
	bool slow = false;

	WRITE_ONCE(w09c_arm, false);
	n = w09c_n;
	for (i = 0; i < n; i++)
		if (w09c_log[i].wr_us > 4000 || w09c_log[i].rd_us > 4000)
			slow = true;
	if (!slow)
		return;
	for (i = 0; i < n; i++)
		pr_emerg("W09C[%u] %s t=%lluus wr6m=%lluus rd6m=%lluus a=0x%x b=0x%x\n",
			 i, w09c_log[i].tag,
			 (unsigned long long)w09c_log[i].t_us,
			 (unsigned long long)w09c_log[i].wr_us,
			 (unsigned long long)w09c_log[i].rd_us,
			 w09c_log[i].a, w09c_log[i].b);
}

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

cat > "$W/mnt/build/w09corediag_make.sh" <<'EOF'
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
    drivers/clk/qcom/clk-alpha-pll.o \
    drivers/clk/qcom/clk-rcg2.o \
    drivers/clk/qcom/clk-branch.o \
    kernel/reboot.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w09corediag-kernel-id
echo W09COREDIAG_BUILT
EOF
chmod +x "$W/mnt/build/w09corediag_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w09corediag_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -60 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w09corediag-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W09COREDIAG_KBUILD_DONE
