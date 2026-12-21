#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
DIAG=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w08xray3-build"
mkdir -p "$OUT"
W=/var/tmp/w08xray3-$$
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

python3 - "$W/mnt/build/src/kernel/reboot.c" "$W/mnt/build/src/fs/erofs/decompressor.c" "$W/mnt/build/src/fs/erofs/inode.c" <<'PY'
import sys

# 1) kernel/reboot.c: write sde54 FIRST, then run local-CPU bench + SMMU GFSR/GFAR and re-write sde54
p = sys.argv[1]
s = open(p).read()
inc_anchor = '#include <linux/kmsg_dump.h>\n'
inc_rep = (
    inc_anchor +
    '#include <linux/blkdev.h>\n'
    '#include <linux/cpufreq.h>\n'
    '#include <linux/device/class.h>\n'
    '#include <linux/fs.h>\n'
    '#include <linux/io.h>\n'
    '#include <linux/ktime.h>\n'
    '#include <linux/vmalloc.h>\n'
)
assert s.count(inc_anchor) == 1
s = s.replace(inc_anchor, inc_rep, 1)

fn_anchor = 'void kernel_restart(char *cmd)\n{\n'
fn_rep = r'''#define W08_DUMP_SZ (512U * 1024U)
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

static void w08_dump_apexd_kmsg(const char *cmd)
{
	u64 t0, t1, acc = 0, sctlr = 0, cntfrq = 0, midr = 0;
	unsigned int i;
	int c;
	void __iomem *smmu;
	u32 gfsr = 0, gfar_lo = 0, gfar_hi = 0;

	pr_emerg("W08_XRAY3 freqs:");
	for_each_online_cpu(c)
		pr_cont(" c%d=%u", c, cpufreq_quick_get(c));
	pr_cont("\n");

	/* Always flush raw kmsg FIRST before any bench/MMIO */
	w08_write_sde54(cmd, "pre");

	t0 = ktime_get_ns();
	for (i = 0; i < 5000000U; i++) {
		asm volatile("add %0, %0, #1" : "+r"(acc));
		asm volatile("" ::: "memory");
	}
	t1 = ktime_get_ns();
	asm volatile("mrs %0, sctlr_el1" : "=r"(sctlr));
	asm volatile("mrs %0, cntfrq_el0" : "=r"(cntfrq));
	asm volatile("mrs %0, midr_el1" : "=r"(midr));
	pr_emerg("W08_BENCH cur_cpu=%d dt_us=%llu sctlr=0x%llx cntfrq=%llu midr=0x%llx\n",
		 raw_smp_processor_id(), (unsigned long long)((t1 - t0) / 1000ULL),
		 (unsigned long long)sctlr, (unsigned long long)cntfrq,
		 (unsigned long long)midr);

	smmu = ioremap(0x15000000ULL, 0x100);
	if (smmu) {
		gfsr = readl_relaxed(smmu + 0x48);
		gfar_lo = readl_relaxed(smmu + 0x40);
		gfar_hi = readl_relaxed(smmu + 0x44);
		iounmap(smmu);
	}
	pr_emerg("W08_SMMU gfsr=0x%x gfar=0x%x%08x\n", gfsr, gfar_hi, gfar_lo);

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

# 2) fs/erofs/decompressor.c: NO dc ivac; use read-only vmap(pgprot_writecombine) guarded by !in_atomic()
p = sys.argv[2]
s = open(p).read()
inc2 = '#include "compress.h"\n'
assert s.count(inc2) == 1
s = s.replace(inc2, inc2 + '#include <linux/cpufreq.h>\n#include <linux/ktime.h>\n#include <linux/preempt.h>\n#include <linux/vmalloc.h>\n', 1)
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
			u8 *before = NULL, *tmp = NULL;
			int r2 = -999999, r3 = -999999, diff_off = -1, last_nz = -1;
			unsigned int i, nzero = 0;
			phys_addr_t pa = page_to_phys(*rq->in);
			u8 *pva = page_address(*rq->in);
			u64 sctlr = 0, t0, t1, acc = 0;
			int can_sleep = !in_atomic() && !irqs_disabled();

			asm volatile("mrs %0, sctlr_el1" : "=r"(sctlr));
			t0 = ktime_get_ns();
			for (i = 0; i < 1000000U; i++) {
				asm volatile("add %0, %0, #1" : "+r"(acc));
				asm volatile("" ::: "memory");
			}
			t1 = ktime_get_ns();
			if (can_sleep && pva) {
				before = kmalloc(PAGE_SIZE, GFP_NOFS);
				tmp = kmalloc(rq->outputsize, GFP_NOFS);
			}
			if (before && pva) {
				struct page *pg = *rq->in;
				u8 *nc;

				memcpy(before, pva, PAGE_SIZE);
				for (i = 0; i < PAGE_SIZE; i++) {
					if (before[i] == 0)
						nzero++;
					else
						last_nz = i;
				}
				if (tmp) {
					if (rq->partial_decoding || !support_0padding)
						r2 = LZ4_decompress_safe_partial(src + inputmargin, tmp,
								rq->inputsize, rq->outputsize, rq->outputsize);
					else
						r2 = LZ4_decompress_safe(src + inputmargin, tmp,
								rq->inputsize, rq->outputsize);
				}
				/* Read-only Normal-NC alias bypasses CPU caches without risking dc ivac faults */
				nc = vmap(&pg, 1, VM_MAP, pgprot_writecombine(PAGE_KERNEL_RO));
				if (nc) {
					for (i = 0; i < PAGE_SIZE; i++) {
						if (before[i] != nc[i]) {
							diff_off = i;
							break;
						}
					}
					if (tmp) {
						if (rq->partial_decoding || !support_0padding)
							r3 = LZ4_decompress_safe_partial(nc + inputmargin, tmp,
									rq->inputsize, rq->outputsize, rq->outputsize);
						else
							r3 = LZ4_decompress_safe(nc + inputmargin, tmp,
									rq->inputsize, rq->outputsize);
					}
					pr_emerg("W08_EROFS3[%d] cpu=%d c0=%u c4=%u c7=%u b_us=%llu sctlr=0x%llx map=%d pa=%pa r2=%d r3_nc=%d diff_off=%d nzero=%u last_nz=%d in_off=%u\n",
						 n, raw_smp_processor_id(),
						 cpufreq_quick_get(0), cpufreq_quick_get(4), cpufreq_quick_get(7),
						 (unsigned long long)((t1 - t0) / 1000ULL),
						 (unsigned long long)sctlr, maptype, &pa, r2, r3, diff_off, nzero, last_nz, inputmargin);
					if (diff_off >= 0) {
						unsigned int doff = diff_off & ~15U;
						print_hex_dump(KERN_EMERG, "W08_DIFFB: ", DUMP_PREFIX_OFFSET, 16, 1, before + doff, min_t(unsigned int, 64, PAGE_SIZE - doff), true);
						print_hex_dump(KERN_EMERG, "W08_DIFFN: ", DUMP_PREFIX_OFFSET, 16, 1, nc + doff, min_t(unsigned int, 64, PAGE_SIZE - doff), true);
					}
					vunmap(nc);
				} else {
					pr_emerg("W08_EROFS3[%d] cpu=%d b_us=%llu map=%d pa=%pa r2=%d nzero=%u last_nz=%d nc=NULL\n",
						 n, raw_smp_processor_id(), (unsigned long long)((t1 - t0) / 1000ULL),
						 maptype, &pa, r2, nzero, last_nz);
				}
				print_hex_dump(KERN_EMERG, "W08_PG000: ", DUMP_PREFIX_OFFSET, 16, 1, before, 64, true);
				if (ret < 0 && (-ret) < (int)PAGE_SIZE) {
					unsigned int eoff = (unsigned int)(-ret) & ~15U;
					if (eoff > 32) eoff -= 32;
					print_hex_dump(KERN_EMERG, "W08_ERRPOS:", DUMP_PREFIX_OFFSET, 16, 1, before + eoff, min_t(unsigned int, 96, PAGE_SIZE - eoff), true);
				}
				if (n == 1 || n == 3) {
					static const unsigned int offs[] = { 0x100, 0x200, 0x400, 0x800, 0xfc0 };
					for (i = 0; i < ARRAY_SIZE(offs); i++) {
						char pfx[20];
						scnprintf(pfx, sizeof(pfx), "W08_O%03x:  ", offs[i]);
						print_hex_dump(KERN_EMERG, pfx, DUMP_PREFIX_OFFSET, 16, 1, before + offs[i], 32, true);
					}
				}
			} else {
				pr_emerg("W08_EROFS3[%d] cpu=%d atomic=%d b_us=%llu pa=%pa\n",
					 n, raw_smp_processor_id(), !can_sleep,
					 (unsigned long long)((t1 - t0) / 1000ULL), &pa);
			}
			kfree(tmp);
			kfree(before);
		}
'''
assert s.count(dec_anchor) == 1
s = s.replace(dec_anchor, dec_rep, 1)
open(p, 'w').write(s)

# 3) fs/erofs/inode.c: NO dc ivac; read-only vmap(pgprot_writecombine) check
p = sys.argv[3]
s = open(p).read()
inc3 = '#include "xattr.h"\n'
assert s.count(inc3) == 1
s = s.replace(inc3, inc3 + '#include <linux/cpufreq.h>\n#include <linux/preempt.h>\n#include <linux/vmalloc.h>\n', 1)
ino_anchor = (
    '\tdefault:\n'
    '\t\terofs_err(sb, "bogus i_mode (%o) @ nid %llu", inode->i_mode,\n'
    '\t\t\t  vi->nid);\n'
)
ino_rep = r'''	default:
		erofs_err(sb, "bogus i_mode (%o) @ nid %llu", inode->i_mode,
			  vi->nid);
		{
			u8 *pva = ptr;
			int diff_off = -1, nzero = 0;
			unsigned int i;
			phys_addr_t pa = virt_addr_valid(pva) ? virt_to_phys(pva) : 0;

			for (i = 0; i < sb->s_blocksize; i++)
				if (pva[i] == 0)
					nzero++;
			if (virt_addr_valid(pva) && !in_atomic() && !irqs_disabled()) {
				struct page *pg = virt_to_page(pva);
				u8 *nc = vmap(&pg, 1, VM_MAP, pgprot_writecombine(PAGE_KERNEL_RO));

				if (nc) {
					for (i = 0; i < sb->s_blocksize; i++) {
						if (pva[i] != nc[i]) {
							diff_off = i;
							break;
						}
					}
					pr_emerg("W08_INODE3 cpu=%d c0=%u c4=%u c7=%u blk=%llu ofs=%u pa=%pa nzero=%d diff_nc=%d\n",
						 raw_smp_processor_id(),
						 cpufreq_quick_get(0), cpufreq_quick_get(4), cpufreq_quick_get(7),
						 (unsigned long long)blkaddr, ofs, &pa, nzero, diff_off);
					if (diff_off >= 0) {
						unsigned int doff = diff_off & ~15U;
						print_hex_dump(KERN_EMERG, "W08_INO_N: ", DUMP_PREFIX_OFFSET, 16, 1, nc + doff, min_t(unsigned int, 64, sb->s_blocksize - doff), true);
					}
					vunmap(nc);
				}
			} else {
				pr_emerg("W08_INODE3 cpu=%d blk=%llu ofs=%u pa=%pa nzero=%d\n",
					 raw_smp_processor_id(), (unsigned long long)blkaddr, ofs, &pa, nzero);
			}
			print_hex_dump(KERN_EMERG, "W08_INO:   ", DUMP_PREFIX_OFFSET, 16, 1, pva + ofs, min_t(unsigned int, 64, sb->s_blocksize - ofs), true);
		}
'''
assert s.count(ino_anchor) == 1
s = s.replace(ino_anchor, ino_rep, 1)
open(p, 'w').write(s)
PY

cat > "$W/mnt/build/w08xray3_make.sh" <<'EOF'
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
    drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o kernel/reboot.o fs/erofs/decompressor.o fs/erofs/inode.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w08xray3-kernel-id
echo W08XRAY3_BUILT
EOF
chmod +x "$W/mnt/build/w08xray3_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w08xray3_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -50 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w08xray3-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W08XRAY3_KBUILD_DONE