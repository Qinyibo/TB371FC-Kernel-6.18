#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=<BASE_OVERLAY_GRAPH>
N=<ACK_BUILD_ROOT>
DIAG=<PROJECT_ROOT>/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w10final-build"
mkdir -p "$OUT"
W=/var/tmp/w10final-$$
mkdir -p "$W/upper" "$W/work" "$W/mnt"
cleanup() {
    umount "$W/mnt/proc" 2>/dev/null || true
    umount "$W/mnt" 2>/dev/null || true
    rm -rf "$W"
}
trap cleanup EXIT

mount -t overlay overlay -o "lowerdir=$SRC_GRAPH/upper:$N,upperdir=$W/upper,workdir=$W/work" "$W/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$W/mnt/proc"

# Keep proven W07 DPU teardown + global_obj_fini NULL guard
patch -N "$W/mnt/build/src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" "$DIAG/w07-build/dpu-kms-w07-clean.patch"

# Clean native fix in msm_mdss.c only (zero reboot.c edits, zero debug probes)
python3 - "$W/mnt/build/src/drivers/gpu/drm/msm/msm_mdss.c" <<'PY'
import sys

p = sys.argv[1]
s = open(p).read()

def rep1(anchor, repl):
    global s
    assert s.count(anchor) == 1, f'anchor mismatch: {anchor!r}'
    s = s.replace(anchor, repl, 1)

rep1('#include <linux/of_platform.h>\n',
     '#include <linux/io.h>\n'
     '#include <linux/ktime.h>\n'
     '#include <linux/of_address.h>\n'
     '#include <linux/of_platform.h>\n')

rep1('\tbool is_mdp5;\n',
     '\tbool is_mdp5;\n'
     '\tbool fw_scanout_halted;\n')

rep1('static int msm_mdss_enable(struct msm_mdss *msm_mdss)\n{',
     r'''/*
 * On TB371FC the bootloader leaves dual-DSI continuous splash active across
 * kernel handoff. Halt firmware scanout once on the first MDSS enable, before
 * reprogramming UBWC or gating DISP_CC_MDSS_MDP_CLK off/on during child probe.
 */
static void msm_mdss_halt_tb371fc_fw_scanout(struct msm_mdss *msm_mdss)
{
	static const u32 ctl_offs[6] = { 0x1000, 0x1200, 0x1400, 0x1600, 0x1800, 0x1a00 };
	static const u32 intf_offs[4] = { 0x6a000, 0x6a800, 0x6b000, 0x6b800 };
	struct device *dev = msm_mdss->dev;
	struct device_node *mdp_np;
	struct resource res;
	void __iomem *mdp;
	u32 prev_f[4] = {}, prev_l[4] = {};
	u32 active = 0, still = 0, ctl_act = 0, ctl_fail = 0;
	unsigned int i, stable = 0, ctl_tries = 0;
	bool have_prev = false;
	ktime_t start, deadline;
	s64 waited_us = 0;

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return;

	mdp_np = of_get_compatible_child(dev->of_node, "qcom,sm8250-dpu");
	if (!mdp_np)
		return;
	if (of_address_to_resource(mdp_np, 0, &res) ||
	    resource_size(&res) < 0x6b800 + 0x280) {
		of_node_put(mdp_np);
		return;
	}
	of_node_put(mdp_np);

	mdp = ioremap(res.start, resource_size(&res));
	if (!mdp) {
		dev_err(dev, "failed to map DPU registers to halt firmware scanout\n");
		return;
	}

	for (i = 0; i < ARRAY_SIZE(ctl_offs); i++)
		if (readl_relaxed(mdp + ctl_offs[i] + 0x0f4))
			ctl_act |= BIT(i);

	for (i = 0; i < ARRAY_SIZE(intf_offs); i++) {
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
			for (i = 0; i < ARRAY_SIZE(intf_offs); i++) {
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
			if (unchanged) {
				if (++stable >= 2)
					break;
			} else {
				stable = 0;
			}
			usleep_range(1000, 1500);
		} while (ktime_compare(ktime_get(), deadline) < 0);
		waited_us = ktime_us_delta(ktime_get(), start);
	}

	for (i = 0; i < ARRAY_SIZE(ctl_offs); i++) {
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
	dev_info(dev, "halted firmware scanout (active=0x%x still=0x%x ctl_act=0x%x wait=%lldus ctl_tries=%u ctl_fail=0x%x)\n",
		 active, still, ctl_act, waited_us, ctl_tries, ctl_fail);
}

static int msm_mdss_enable(struct msm_mdss *msm_mdss)
{''')

rep1('\tret = clk_bulk_prepare_enable(msm_mdss->num_clocks, msm_mdss->clocks);\n'
     '\tif (ret) {\n'
     '\t\tdev_err(msm_mdss->dev, "clock enable failed, ret:%d\\n", ret);\n'
     '\t\treturn ret;\n'
     '\t}\n',
     '\tret = clk_bulk_prepare_enable(msm_mdss->num_clocks, msm_mdss->clocks);\n'
     '\tif (ret) {\n'
     '\t\tdev_err(msm_mdss->dev, "clock enable failed, ret:%d\\n", ret);\n'
     '\t\treturn ret;\n'
     '\t}\n'
     '\n'
     '\tif (!msm_mdss->fw_scanout_halted) {\n'
     '\t\tmsm_mdss->fw_scanout_halted = true;\n'
     '\t\tmsm_mdss_halt_tb371fc_fw_scanout(msm_mdss);\n'
     '\t}\n')

open(p, 'w').write(s)
PY

# Save clean standalone patch for traceability
diff -u "$N/build/src/drivers/gpu/drm/msm/msm_mdss.c" "$W/mnt/build/src/drivers/gpu/drm/msm/msm_mdss.c" > "$OUT/msm-mdss-w10-halt-fw-scanout.patch" || true

cat > "$W/mnt/build/w10final_make.sh" <<'EOF'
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
    Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w10final-kernel-id
# Confirm zero diagnostic symbols leaked into vmlinux
! llvm-nm out/vmlinux | grep -qE 'w09p_|w09e_|w09c_|w08_dump_fail|w08_write_sde54'
echo W10FINAL_BUILT_CLEAN
EOF
chmod +x "$W/mnt/build/w10final_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w10final_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -60 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w10final-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W10FINAL_KBUILD_DONE
