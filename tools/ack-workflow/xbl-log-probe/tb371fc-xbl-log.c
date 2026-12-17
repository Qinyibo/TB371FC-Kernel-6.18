// SPDX-License-Identifier: GPL-2.0-only
/*
 * Read-only snapshot of the Lenovo TB371FC XBL/UEFI log.
 *
 * The reserved-memory node must describe exactly one no-map region at
 * 0x80880000 + 0x14000.  The region is mapped WB only long enough to copy
 * it into a private buffer; debugfs exposes that buffer read-only to root.
 */

#include <linux/debugfs.h>
#include <linux/err.h>
#include <linux/errno.h>
#include <linux/io.h>
#include <linux/ioport.h>
#include <linux/kernel.h>
#include <linux/mm.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_address.h>
#include <linux/slab.h>
#include <linux/string.h>
#include <linux/types.h>

#define TB371FC_XBL_LOG_START	0x80880000ULL
#define TB371FC_XBL_LOG_SIZE	0x14000UL

struct tb371fc_xbl_log {
	struct debugfs_blob_wrapper blob;
	struct dentry *dentry;
	void *snapshot;
};

static struct tb371fc_xbl_log tb371fc_xbl_log;

static int tb371fc_xbl_log_check(struct device_node *node)
{
	struct device_node *parent;
	struct resource res;
	struct device_node *reserved;
	int cells, expected;
	int ret;

	parent = of_get_parent(node);
	if (!parent)
		return -EINVAL;

	reserved = of_find_node_by_path("/reserved-memory");
	if (parent != reserved) {
		of_node_put(reserved);
		ret = -EINVAL;
		goto out_put_parent;
	}
	of_node_put(reserved);

	if (!of_property_read_bool(node, "no-map")) {
		ret = -EINVAL;
		goto out_put_parent;
	}

	cells = of_property_count_elems_of_size(node, "reg", sizeof(u32));
	if (cells < 0) {
		ret = cells;
		goto out_put_parent;
	}

	expected = of_n_addr_cells(node) + of_n_size_cells(node);
	if (expected <= 0 || cells != expected) {
		ret = -EINVAL;
		goto out_put_parent;
	}

	ret = of_address_to_resource(node, 0, &res);
	if (ret)
		goto out_put_parent;

	if (res.start != TB371FC_XBL_LOG_START ||
	    resource_size(&res) != TB371FC_XBL_LOG_SIZE) {
		ret = -EINVAL;
		goto out_put_parent;
	}

	if (region_intersects(res.start, resource_size(&res),
			      IORESOURCE_SYSTEM_RAM,
			      IORES_DESC_NONE) != REGION_DISJOINT) {
		ret = -EBUSY;
		goto out_put_parent;
	}

	ret = 0;

out_put_parent:
	of_node_put(parent);
	return ret;
}

static int tb371fc_xbl_log_snapshot(void)
{
	void *mapped;
	void *snapshot;

	snapshot = kmalloc(TB371FC_XBL_LOG_SIZE, GFP_KERNEL);
	if (!snapshot)
		return -ENOMEM;

	mapped = memremap(TB371FC_XBL_LOG_START, TB371FC_XBL_LOG_SIZE,
			  MEMREMAP_WB);
	if (!mapped) {
		kfree(snapshot);
		return -ENOMEM;
	}

	memcpy(snapshot, mapped, TB371FC_XBL_LOG_SIZE);
	memunmap(mapped);

	tb371fc_xbl_log.snapshot = snapshot;
	tb371fc_xbl_log.blob.data = snapshot;
	tb371fc_xbl_log.blob.size = TB371FC_XBL_LOG_SIZE;

	return 0;
}

static int __init tb371fc_xbl_log_init(void)
{
	struct device_node *node;
	struct dentry *dentry;
	int ret;

	node = of_find_compatible_node(NULL, NULL, "lenovo,tb371fc-xbl-uefi-log");
	if (!node)
		return -ENODEV;

	ret = tb371fc_xbl_log_check(node);
	of_node_put(node);
	if (ret)
		return ret;

	ret = tb371fc_xbl_log_snapshot();
	if (ret)
		return ret;

	dentry = debugfs_create_blob("tb371fc_xbl_uefi_log", 0400, NULL,
				     &tb371fc_xbl_log.blob);
	if (IS_ERR_OR_NULL(dentry)) {
		ret = dentry ? (int)PTR_ERR(dentry) : -ENODEV;
		tb371fc_xbl_log.blob.data = NULL;
		tb371fc_xbl_log.blob.size = 0;
		kfree(tb371fc_xbl_log.snapshot);
		tb371fc_xbl_log.snapshot = NULL;
		return ret;
	}

	tb371fc_xbl_log.dentry = dentry;
	return 0;
}

static void __exit tb371fc_xbl_log_exit(void)
{
	if (!IS_ERR_OR_NULL(tb371fc_xbl_log.dentry)) {
		debugfs_remove(tb371fc_xbl_log.dentry);
		tb371fc_xbl_log.dentry = NULL;
	}

	tb371fc_xbl_log.blob.data = NULL;
	tb371fc_xbl_log.blob.size = 0;
	kfree(tb371fc_xbl_log.snapshot);
	tb371fc_xbl_log.snapshot = NULL;
}

module_init(tb371fc_xbl_log_init);
module_exit(tb371fc_xbl_log_exit);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Read-only TB371FC XBL/UEFI log snapshot");
