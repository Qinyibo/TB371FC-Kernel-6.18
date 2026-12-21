#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
DIAG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w07-build"
mkdir -p "$OUT"
W=/var/tmp/w07clean-$$
mkdir -p "$W/upper" "$W/work" "$W/mnt"
cleanup() {
    umount "$W/mnt/proc" 2>/dev/null || true
    umount "$W/mnt" 2>/dev/null || true
    rm -rf "$W"
}
trap cleanup EXIT

mount -t overlay overlay -o "lowerdir=$SRC_GRAPH/upper:$N,upperdir=$W/upper,workdir=$W/work" "$W/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$W/mnt/proc"

# Clean W07: ONLY drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c (NO qcom-wdt diag!)
python3 - "$W/mnt/build/src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()

inc_anchor = '#include <linux/debugfs.h>\n'
inc_rep = inc_anchor + '#include <linux/delay.h>\n'
assert s.count(inc_anchor) == 1
s = s.replace(inc_anchor, inc_rep, 1)

fini_anchor = (
    'static void dpu_kms_global_obj_fini(struct dpu_kms *dpu_kms)\n'
    '{\n'
    '\tdrm_atomic_private_obj_fini(&dpu_kms->global_state);\n'
    '}\n'
)
fini_rep = (
    'static void dpu_kms_global_obj_fini(struct dpu_kms *dpu_kms)\n'
    '{\n'
    '\tif (!dpu_kms->global_state.funcs)\n'
    '\t\treturn;\n'
    '\n'
    '\tdrm_atomic_private_obj_fini(&dpu_kms->global_state);\n'
    '\tdpu_kms->global_state.funcs = NULL;\n'
    '}\n'
)
assert s.count(fini_anchor) == 1
s = s.replace(fini_anchor, fini_rep, 1)

halt_anchor = r'''static int dpu_kms_halt_legacy_scanout(struct dpu_kms *kms)
{
	const struct dpu_mdss_cfg *cat = kms->catalog;
	struct drm_device *dev = kms->dev;
	unsigned int i;
	int ret;

	for (i = 0; i < cat->intf_count; i++) {
		const struct dpu_intf_cfg *cfg = &cat->intf[i];
		struct dpu_hw_intf *intf;

		if (cfg->type == INTF_NONE)
			continue;
		intf = dpu_hw_intf_init(dev, cfg, kms->mmio, cat->mdss_ver);
		if (IS_ERR(intf))
			return PTR_ERR(intf);
		if (intf->ops.enable_timing)
			intf->ops.enable_timing(intf, false);
		drmm_kfree(dev, intf);
	}

	for (i = 0; i < cat->ctl_count; i++) {
		struct dpu_hw_ctl *ctl;

		ctl = dpu_hw_ctl_init(dev, &cat->ctl[i], kms->mmio,
				      cat->mdss_ver, cat->mixer_count, cat->mixer);
		if (IS_ERR(ctl))
			return PTR_ERR(ctl);

		/* The native reset operation polls CTL_SW_RESET with a timeout. */
		ret = ctl->ops.reset ? ctl->ops.reset(ctl) : -EOPNOTSUPP;
		drmm_kfree(dev, ctl);
		if (ret)
			return ret;
	}

	drm_info(dev, "Disabled firmware scanout (%u interfaces, %u CTLs)\n",
		 cat->intf_count, cat->ctl_count);
	return 0;
}'''

halt_rep = r'''static int dpu_kms_halt_legacy_scanout(struct dpu_kms *kms)
{
	const struct dpu_mdss_cfg *cat = kms->catalog;
	struct drm_device *dev = kms->dev;
	struct dpu_hw_intf *intfs[INTF_MAX] = {};
	struct dpu_hw_intf_status st;
	u32 prev_frame[INTF_MAX] = {}, prev_line[INTF_MAX] = {};
	unsigned int i, active_mask = 0, still_active = 0, ctl_retries = 0;
	unsigned int stable = 0;
	bool have_prev = false;
	ktime_t start, deadline;
	s64 waited_us = 0;
	int ret = 0;

	if (cat->intf_count > ARRAY_SIZE(intfs))
		return -EINVAL;

	for (i = 0; i < cat->intf_count; i++) {
		const struct dpu_intf_cfg *cfg = &cat->intf[i];
		struct dpu_hw_intf *intf;

		if (cfg->type == INTF_NONE)
			continue;
		intf = dpu_hw_intf_init(dev, cfg, kms->mmio, cat->mdss_ver);
		if (IS_ERR(intf)) {
			ret = PTR_ERR(intf);
			goto free_intfs;
		}
		intfs[i] = intf;
		if (intf->ops.get_status) {
			memset(&st, 0, sizeof(st));
			intf->ops.get_status(intf, &st);
			if (st.is_en)
				active_mask |= BIT(i);
		}
		if (intf->ops.enable_timing)
			intf->ops.enable_timing(intf, false);
	}

	/*
	 * Video-mode INTF timing disable latches at end-of-frame (~6.9-16.7 ms),
	 * while INTF_STATUS.is_en can stay asserted until CTL reset on DPU 6.0.
	 * Wait until scanout stops (is_en clears or frame/line counters hold
	 * steady for ~2 ms), capped at 30 ms, before issuing CTL_SW_RESET.
	 */
	if (active_mask) {
		start = ktime_get();
		deadline = ktime_add_ms(start, 30);
		do {
			bool unchanged = have_prev;

			still_active = 0;
			for (i = 0; i < cat->intf_count; i++) {
				if (!intfs[i] || !intfs[i]->ops.get_status)
					continue;
				memset(&st, 0, sizeof(st));
				intfs[i]->ops.get_status(intfs[i], &st);
				if (st.is_en) {
					still_active |= BIT(i);
					if (!have_prev ||
					    st.frame_count != prev_frame[i] ||
					    st.line_count != prev_line[i])
						unchanged = false;
					prev_frame[i] = st.frame_count;
					prev_line[i] = st.line_count;
				}
			}
			have_prev = true;
			if (!still_active)
				break;
			if (unchanged) {
				if (++stable >= 2)
					break;
			} else {
				stable = 0;
			}
			usleep_range(1000, 1500);
		} while (ktime_compare_safe(ktime_get(), deadline) < 0);
		waited_us = ktime_us_delta(ktime_get(), start);
	}

free_intfs:
	for (i = 0; i < cat->intf_count; i++) {
		if (intfs[i])
			drmm_kfree(dev, intfs[i]);
	}
	if (ret)
		return ret;

	for (i = 0; i < cat->ctl_count; i++) {
		struct dpu_hw_ctl *ctl;
		int tries = 0;

		ctl = dpu_hw_ctl_init(dev, &cat->ctl[i], kms->mmio,
				      cat->mdss_ver, cat->mixer_count, cat->mixer);
		if (IS_ERR(ctl))
			return PTR_ERR(ctl);

		/* The native reset operation polls CTL_SW_RESET for 2 ms. */
		ret = ctl->ops.reset ? ctl->ops.reset(ctl) : -EOPNOTSUPP;
		while (ret == -EINVAL && ctl->ops.wait_reset_status && tries < 25) {
			tries++;
			ctl_retries++;
			ret = ctl->ops.wait_reset_status(ctl);
		}
		drmm_kfree(dev, ctl);
		if (ret) {
			drm_err(dev, "firmware scanout %s reset failed after %d retries: %d\n",
				cat->ctl[i].name, tries, ret);
			return ret;
		}
	}

	drm_info(dev, "Disabled firmware scanout (%u interfaces, %u CTLs, active=0x%x, still=0x%x, wait=%lldus, ctl_retries=%u)\n",
		 cat->intf_count, cat->ctl_count, active_mask, still_active, waited_us, ctl_retries);
	return 0;
}'''
assert s.count(halt_anchor) == 1
s = s.replace(halt_anchor, halt_rep, 1)
open(p, 'w').write(s)
PY
diff -u "$N/build/src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" "$W/mnt/build/src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" > "$OUT/dpu-kms-w07-clean.patch" || true

cat > "$W/mnt/build/w07_make.sh" <<'EOF'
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
    drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w07-kernel-id
echo W07_BUILT
EOF
chmod +x "$W/mnt/build/w07_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w07_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -50 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w07-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W07_KBUILD_DONE
