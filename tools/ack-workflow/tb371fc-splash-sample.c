// SPDX-License-Identifier: GPL-2.0
/*
 * TB371FC early boot splash sanity sample.
 *
 * Opt-in diagnostic for an authorized Lenovo TB371FC development unit only.
 * This file is not wired into any Makefile or Kconfig by itself; a test build
 * must explicitly include it. It is read-only and runs once at early_initcall.
 *
 * It only touches the DT-described reserved splash buffer when the exact
 * boot-splash@9c000000 resource is available, no-map, and has the expected
 * geometry. Rows 0..767 are skipped so the mapping never overlaps the 8 MiB
 * display ramdump at the start of the same reserved region.
 */

#include <linux/build_bug.h>
#include <linux/init.h>
#include <linux/io.h>
#include <linux/ioport.h>
#include <linux/math.h>
#include <linux/mm.h>
#include <linux/of.h>
#include <linux/of_address.h>
#include <linux/printk.h>
#include <linux/types.h>

#define SPLASH_LOG "TB371FC_SPLASH_EARLY"

#define SPLASH_PHYS_BASE	0x9c000000ULL
#define SPLASH_RES_SIZE		0x02300000ULL
#define SPLASH_RAMDUMP_SIZE	0x00800000ULL	/* 8 MiB at the same base */

#define SPLASH_WIDTH		2944U
#define SPLASH_HEIGHT		1840U
#define SPLASH_STRIDE		11776U
#define SPLASH_BPP		4U

#define SPLASH_MAP_FIRST_ROW	768U
#define SPLASH_MAP_ROWS		(SPLASH_HEIGHT - SPLASH_MAP_FIRST_ROW)

#define SPLASH_SAMPLE_COLS	128U
#define SPLASH_SAMPLE_ROWS	64U
#define SPLASH_SAMPLE_XSTEP	(SPLASH_WIDTH / SPLASH_SAMPLE_COLS)	/* 23 */
#define SPLASH_SAMPLE_YSTEP	((SPLASH_MAP_ROWS - 1) / \
				 (SPLASH_SAMPLE_ROWS - 1))		/* 17 */

#define SPLASH_THUMB_COLS	32U
#define SPLASH_THUMB_ROWS	16U
#define SPLASH_THUMB_COL_DIV	(SPLASH_SAMPLE_COLS / SPLASH_THUMB_COLS)
#define SPLASH_THUMB_ROW_DIV	(SPLASH_SAMPLE_ROWS / SPLASH_THUMB_ROWS)
#define SPLASH_SAMPLES_PER_CELL	(SPLASH_THUMB_COL_DIV * SPLASH_THUMB_ROW_DIV)

#define SPLASH_RGB_MASK		0x00ffffffU
#define SPLASH_ASCII_RAMP	" .:-=+*#%@"

static int __init tb371fc_splash_early(void)
{
	struct device_node *node;
	struct resource res;
	void __iomem *fb;
	u16 sum[SPLASH_THUMB_ROWS][SPLASH_THUMB_COLS] = { 0 };
	u64 res_end, map_start, map_end;
	size_t map_len, last_off;
	unsigned int samples = 0, nonblack = 0, diff = 0;
	unsigned int x, y, sx, sy, tx, ty;
	u32 first = 0;
	int ret;

	BUILD_BUG_ON((u64)SPLASH_MAP_FIRST_ROW * SPLASH_STRIDE <
		     SPLASH_RAMDUMP_SIZE);
	BUILD_BUG_ON((u64)SPLASH_HEIGHT * SPLASH_STRIDE > SPLASH_RES_SIZE);
	BUILD_BUG_ON(SPLASH_SAMPLE_XSTEP * (SPLASH_SAMPLE_COLS - 1) >=
		     SPLASH_WIDTH);
	BUILD_BUG_ON(SPLASH_SAMPLE_YSTEP * (SPLASH_SAMPLE_ROWS - 1) !=
		     SPLASH_MAP_ROWS - 1);
	BUILD_BUG_ON(SPLASH_SAMPLES_PER_CELL * SPLASH_THUMB_COLS *
		     SPLASH_THUMB_ROWS !=
		     SPLASH_SAMPLE_COLS * SPLASH_SAMPLE_ROWS);

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return 0;

	node = of_find_node_by_path("/reserved-memory/boot-splash@9c000000");
	if (!node) {
		pr_info(SPLASH_LOG ": skip: boot-splash node missing\n");
		return 0;
	}

	if (!of_device_is_available(node)) {
		pr_info(SPLASH_LOG ": skip: boot-splash node unavailable\n");
		goto out_put;
	}

	if (!of_property_read_bool(node, "no-map")) {
		pr_info(SPLASH_LOG ": skip: boot-splash is not no-map\n");
		goto out_put;
	}

	ret = of_address_to_resource(node, 0, &res);
	if (ret) {
		pr_info(SPLASH_LOG ": skip: of_address_to_resource=%d\n", ret);
		goto out_put;
	}

	if (res.start != SPLASH_PHYS_BASE ||
	    resource_size(&res) != SPLASH_RES_SIZE) {
		pr_info(SPLASH_LOG ": skip: resource %#llx+%#llx, expected %#llx+%#llx\n",
			(unsigned long long)res.start,
			(unsigned long long)resource_size(&res),
			(unsigned long long)SPLASH_PHYS_BASE,
			(unsigned long long)SPLASH_RES_SIZE);
		goto out_put;
	}

	of_node_put(node);

	res_end = (u64)res.start + resource_size(&res);
	map_start = (u64)res.start + (u64)SPLASH_MAP_FIRST_ROW * SPLASH_STRIDE;
	map_end = map_start + (u64)SPLASH_MAP_ROWS * SPLASH_STRIDE;

	if (map_start < (u64)res.start + SPLASH_RAMDUMP_SIZE ||
	    map_end > res_end) {
		pr_info(SPLASH_LOG ": skip: window %#llx..%#llx unsafe in %#llx..%#llx\n",
			(unsigned long long)map_start,
			(unsigned long long)map_end,
			(unsigned long long)res.start,
			(unsigned long long)res_end);
		return 0;
	}

	/* Keep page-aligned edges inside the reserved range and above ramdump. */
	map_start = round_down(map_start, PAGE_SIZE);
	map_end = round_up(map_end, PAGE_SIZE);
	if (map_start < (u64)res.start + SPLASH_RAMDUMP_SIZE ||
	    map_end > res_end) {
		pr_info(SPLASH_LOG ": skip: aligned window outside safe range\n");
		return 0;
	}

	map_len = (size_t)(map_end - map_start);
	last_off = (size_t)(SPLASH_MAP_ROWS - 1) * SPLASH_STRIDE +
		   (size_t)(SPLASH_SAMPLE_XSTEP * (SPLASH_SAMPLE_COLS - 1)) *
		   SPLASH_BPP;
	if (last_off > map_len || map_len - last_off < sizeof(u32)) {
		pr_info(SPLASH_LOG ": skip: sample offset %#zx outside map %#zx\n",
			last_off, map_len);
		return 0;
	}

	pr_info(SPLASH_LOG ": range ok phys=%#llx+%#llx map=%#llx+%#llx rows=%u..%u\n",
		(unsigned long long)res.start,
		(unsigned long long)resource_size(&res),
		(unsigned long long)map_start,
		(unsigned long long)map_len,
		SPLASH_MAP_FIRST_ROW, SPLASH_HEIGHT - 1);

	fb = ioremap_wc((phys_addr_t)map_start, map_len);
	if (!fb) {
		pr_info(SPLASH_LOG ": skip: ioremap_wc failed\n");
		return 0;
	}

	/* Fixed sparse grid: 128x64 samples, 4x4 samples per thumb cell. */
	for (sy = 0; sy < SPLASH_SAMPLE_ROWS; sy++) {
		y = SPLASH_MAP_FIRST_ROW + sy * SPLASH_SAMPLE_YSTEP;

		for (sx = 0; sx < SPLASH_SAMPLE_COLS; sx++) {
			size_t off;
			u32 px, rgb;
			unsigned int r, g, b, lum;

			x = sx * SPLASH_SAMPLE_XSTEP;
			off = (size_t)(y - SPLASH_MAP_FIRST_ROW) *
			      SPLASH_STRIDE + (size_t)x * SPLASH_BPP;

			/* The mapping is read-only; do not add MMIO regs. */
			px = readl_relaxed(fb + off);
			rgb = px & SPLASH_RGB_MASK;

			if (!samples)
				first = rgb;
			else if (rgb != first)
				diff++;
			if (rgb)
				nonblack++;
			samples++;

			r = (px >> 16) & 0xff;
			g = (px >> 8) & 0xff;
			b = px & 0xff;
			lum = (r * 77 + g * 150 + b * 29) >> 8;
			sum[sy / SPLASH_THUMB_ROW_DIV]
			   [sx / SPLASH_THUMB_COL_DIV] += (u16)lum;
		}
	}

	iounmap(fb);

	pr_info(SPLASH_LOG ": samples=%u nonblack=%u diff_first=%u alpha-masked\n",
		samples, nonblack, diff);
	pr_info(SPLASH_LOG ": thumb %ux%u rows %u..%u\n",
		SPLASH_THUMB_COLS, SPLASH_THUMB_ROWS,
		SPLASH_MAP_FIRST_ROW, SPLASH_HEIGHT - 1);

	for (ty = 0; ty < SPLASH_THUMB_ROWS; ty++) {
		char line[SPLASH_THUMB_COLS + 1];
		u32 avg, level;

		for (tx = 0; tx < SPLASH_THUMB_COLS; tx++) {
			avg = sum[ty][tx] / SPLASH_SAMPLES_PER_CELL;
			level = avg * (sizeof(SPLASH_ASCII_RAMP) - 2) / 255;
			line[tx] = SPLASH_ASCII_RAMP[level];
		}
		line[SPLASH_THUMB_COLS] = '\0';
		pr_info(SPLASH_LOG ": |%s|\n", line);
	}

	return 0;

out_put:
	of_node_put(node);
	return 0;
}

early_initcall(tb371fc_splash_early);
