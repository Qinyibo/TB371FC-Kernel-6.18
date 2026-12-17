// SPDX-License-Identifier: GPL-2.0
/* Staged diagnostics only: apply one fixed CCI1 enable overlay on a dormant candidate. */
#include <linux/module.h>
#include <linux/of.h>
#include <linux/delay.h>
#include "cci1-fixed-dtbo.h"
static bool armed;
module_param(armed, bool, 0400);
MODULE_PARM_DESC(armed, "explicitly arm CCI1 diagnostics after successful Android boot");
static int overlay = -1;
static int __init start(void)
{
    struct device_node *cci, *bus, *sensor;
    int ret;
    if (!armed || !of_machine_is_compatible("lenovo,tb371fc"))
        return -EPERM;
    cci=of_find_node_by_path("/soc@0/cci@ac50000");
    sensor=of_find_node_by_path("/soc@0/cci@ac50000/i2c-bus@0/camera@20");
    bus=of_find_node_by_path("/soc@0/cci@ac50000/i2c-bus@0");
    if (!cci || !bus || sensor || of_device_is_available(cci) ||
        of_get_child_count(bus)) {
        ret=-EINVAL;
        goto done;
    }
    pr_info("TB371FC_CCI1_ONLY overlay begin: controller-only, no sensor or supply changes\n");
    ret=of_overlay_fdt_apply(cci1_dtbo, sizeof(cci1_dtbo), &overlay, NULL);
    pr_info("TB371FC_CCI1_ONLY overlay result=%d cookie=%d\n",ret,overlay);
    if (ret && overlay > 0) {
        of_overlay_remove(&overlay);
        overlay=-1;
    }
done:
    of_node_put(sensor);
    of_node_put(bus);
    of_node_put(cci);
    return ret;
}
static void __exit stop(void)
{
    if (overlay>=0) {
        int ret=of_overlay_remove(&overlay);
        pr_info("TB371FC_CCI1_ONLY remove result=%d\n",ret);
    }
}
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
