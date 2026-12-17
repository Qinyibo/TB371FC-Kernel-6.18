// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/of.h>
#include "afe-live.h"

static int ov;
static int __init tb_fe_init(void)
{
 struct device_node *n, *child;
 int ret;
 if (!of_machine_is_compatible("lenovo,tb371fc") &&
     !of_machine_is_compatible("lenovo,spinel"))
  return -ENODEV;
 n = of_find_node_by_path("/soc@0/remoteproc@17300000/glink-edge/apr/service@4/dais");
 if (!n)
  return -ENODEV;
 child = of_get_next_child(n, NULL);
 of_node_put(n);
 if (child) {
  of_node_put(child);
  return -EEXIST;
 }
 ret = of_overlay_fdt_apply(fe_blob, sizeof(fe_blob), &ov, NULL);
 if (ret && ov)
  of_overlay_remove(&ov);
 if (!ret)
  pr_info("TB371FC_LIVE_AFE: added only stock AFE primary TDM setup\n");
 return ret;
}
static void __exit tb_fe_exit(void)
{
 if (of_overlay_remove(&ov))
  pr_warn("TB371FC_LIVE_AFE: cannot remove overlay while consumer is attached\n");
}
module_init(tb_fe_init);
module_exit(tb_fe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC volatile stock AFE TDM setup");
