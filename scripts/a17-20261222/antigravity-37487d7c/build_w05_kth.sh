#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w05-build
mkdir -p "$OUT"
W=/var/tmp/w05kth-$$
mkdir -p "$W/upper" "$W/work" "$W/mnt"
cleanup() {
    umount "$W/mnt/proc" 2>/dev/null || true
    umount "$W/mnt" 2>/dev/null || true
    rm -rf "$W"
}
trap cleanup EXIT

mount -t overlay overlay -o "lowerdir=$SRC_GRAPH/upper:$N,upperdir=$W/upper,workdir=$W/work" "$W/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$W/mnt/proc"

python3 - "$W/mnt/build/src/drivers/watchdog/qcom-wdt.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()

inc_anchor = '#include <linux/watchdog.h>\n'
inc_rep = (
    inc_anchor +
    '#include <linux/atomic.h>\n'
    '#include <linux/blkdev.h>\n'
    '#include <linux/device/class.h>\n'
    '#include <linux/fs.h>\n'
    '#include <linux/kmsg_dump.h>\n'
    '#include <linux/kthread.h>\n'
    '#include <linux/reboot.h>\n'
    '#include <linux/sched/debug.h>\n'
    '#include <linux/vmalloc.h>\n'
)
assert s.count(inc_anchor) == 1
s = s.replace(inc_anchor, inc_rep, 1)

def_anchor = '#define QCOM_WDT_ENABLE\t\tBIT(0)\n'
def_rep = def_anchor + r'''
static bool arm_at_probe;
module_param(arm_at_probe, bool, 0444);

#define W05_DUMP_SZ (512U * 1024U)
static atomic_t w05_cancelled = ATOMIC_INIT(0);

static int w05_dump_kthread(void *data)
{
	struct kmsg_dump_iter iter;
	struct device *bdev_dev;
	struct file *bf;
	struct block_device *bdev;
	char *buf;
	size_t dlen = 0, hlen;
	loff_t pos = 0;
	ssize_t wr;
	int i;

	for (i = 0; i < 30; i++) {
		if (atomic_read(&w05_cancelled))
			return 0;
		msleep(1000);
	}
	if (atomic_read(&w05_cancelled))
		return 0;

	pr_emerg("TB371FC_W05_DUMP_START t_ms=%lld\n", ktime_to_ms(ktime_get()));
	pr_emerg("TB371FC_W05_UNINTERRUPTIBLE:\n");
	show_state_filter(TASK_UNINTERRUPTIBLE);
	pr_emerg("TB371FC_W05_RUNNING:\n");
	show_state_filter(TASK_RUNNING);

	if (atomic_read(&w05_cancelled))
		return 0;

	bdev_dev = class_find_device_by_name(&block_class, "sde54");
	if (!bdev_dev) {
		pr_emerg("TB371FC_W05_NO_SDE54\n");
		panic("TB371FC_W05_NO_SDE54");
	}
	bf = bdev_file_open_by_dev(bdev_dev->devt, BLK_OPEN_WRITE, NULL, NULL);
	put_device(bdev_dev);
	if (IS_ERR(bf)) {
		pr_emerg("TB371FC_W05_OPEN_ERR %ld\n", PTR_ERR(bf));
		emergency_restart();
	}
	bdev = file_bdev(bf);
	if (!bdev->bd_meta_info ||
	    strcmp((const char *)bdev->bd_meta_info->volname, "logdump") != 0 ||
	    bdev_nr_bytes(bdev) < W05_DUMP_SZ) {
		pr_emerg("TB371FC_W05_SAFETY_ABORT\n");
		fput(bf);
		emergency_restart();
	}

	buf = vzalloc(W05_DUMP_SZ);
	if (!buf) {
		fput(bf);
		emergency_restart();
	}

	kmsg_dump_rewind(&iter);
	kmsg_dump_get_buffer(&iter, true, buf + 128, W05_DUMP_SZ - 128, &dlen);
	hlen = scnprintf(buf, 128, "TB371FC_W05_DUMP len=%zu t_ms=%lld\n",
			 dlen, ktime_to_ms(ktime_get()));
	if (hlen < 128)
		memset(buf + hlen, ' ', 127 - hlen);
	buf[127] = '\n';

	wr = kernel_write(bf, buf, W05_DUMP_SZ, &pos);
	sync_blockdev(bdev);
	pr_emerg("TB371FC_W05_WROTE wr=%zd dlen=%zu\n", wr, dlen);
	fput(bf);
	vfree(buf);
	/* Immediately reboot cleanly once dump is safely on flash */
	emergency_restart();
	return 0;
}
'''
assert s.count(def_anchor) == 1
s = s.replace(def_anchor, def_rep, 1)

stop_anchor = 'static int qcom_wdt_stop(struct watchdog_device *wdd)\n{\n\tstruct qcom_wdt *wdt = to_qcom_wdt(wdd);\n'
stop_rep = stop_anchor + '\tatomic_set(&w05_cancelled, 1);\n'
assert s.count(stop_anchor) == 1
s = s.replace(stop_anchor, stop_rep, 1)

probe_anchor = '\tif (qcom_wdt_is_running(&wdt->wdd)) {\n\t\tqcom_wdt_start(&wdt->wdd);\n\t\tset_bit(WDOG_HW_RUNNING, &wdt->wdd.status);\n\t}\n'
probe_rep = (
    '\t{\n'
    '\t\tint running = qcom_wdt_is_running(&wdt->wdd);\n\n'
    '\t\tif (arm_at_probe || running) {\n'
    '\t\t\tqcom_wdt_start(&wdt->wdd);\n'
    '\t\t\tset_bit(WDOG_HW_RUNNING, &wdt->wdd.status);\n'
    '\t\t\tkthread_run(w05_dump_kthread, NULL, "w05_dump");\n'
    '\t\t}\n'
    '\t\tdev_info(dev, "TB371FC_WDT arm_at_probe=%d was_running=%d timeout=%u pretimeout=%u kthread=30s\\n",\n'
    '\t\t\t arm_at_probe, running, wdt->wdd.timeout, wdt->wdd.pretimeout);\n'
    '\t}\n'
)
assert s.count(probe_anchor) == 1
s = s.replace(probe_anchor, probe_rep, 1)
open(p, 'w').write(s)
PY
diff -u "$N/build/src/drivers/watchdog/qcom-wdt.c" "$W/mnt/build/src/drivers/watchdog/qcom-wdt.c" > "$OUT/qcom-wdt-w05-kth.patch" || true

cat > "$W/mnt/build/w05_make.sh" <<'EOF'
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
    drivers/watchdog/qcom-wdt.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w05-kernel-id
echo W05_BUILT
EOF
chmod +x "$W/mnt/build/w05_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w05_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -40 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w05-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W05_KBUILD_DONE
