// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/of.h>
#include "fixed-dtbo.h"
static bool armed;
module_param(armed, bool, 0400);
static int overlay;
static bool match(const char *path, u32 phandle)
{
 struct device_node *n=of_find_node_by_path(path);
 bool ok=n && n->phandle==phandle && of_device_is_available(n);
 of_node_put(n);
 return ok;
}
static int __init start(void)
{
 struct device_node *cci, *bus, *rails;
 int rc;
 if (!armed || !of_machine_is_compatible("lenovo,tb371fc"))
  return -EPERM;
 if (!match("/soc@0/pinctrl@f100000", 0x4a) ||
     !match("/soc@0/clock-controller@ad00000", 0xc0) ||
     !match("/soc@0/rsc@18200000/regulators-1/smps8", 0xe0) ||
     !match("/soc@0/rsc@18200000/regulators-1/bob", 0xe1) ||
     !match("/soc@0/rsc@18200000/regulators-1/ldo5", 0x117))
  return -EINVAL;
 cci=of_find_node_by_path("/soc@0/cci@ac50000");
 bus=of_find_node_by_path("/soc@0/cci@ac50000/i2c-bus@0");
 rails=of_find_node_by_path("/soc@0/rsc@18200000/regulators-tb371fc-front");
 rc=(!cci || !of_device_is_available(cci) || !bus ||
     of_get_child_count(bus) || rails) ? -EINVAL : 0;
 of_node_put(rails);
 of_node_put(bus);
 of_node_put(cci);
 if (rc)
  return rc;
 pr_info("TB371FC_HI1339_RUNTIME add standard RPMh rails and ID-only sensor node\n");
 rc=of_overlay_fdt_apply(fixed_dtbo, sizeof(fixed_dtbo), &overlay, NULL);
 pr_info("TB371FC_HI1339_RUNTIME result=%d cookie=%d\n", rc, overlay);
 if (rc && overlay>0)
  of_overlay_remove(&overlay);
 return rc;
}
static void __exit stop(void)
{
 if (overlay>0)
  of_overlay_remove(&overlay);
}
module_init(start);
module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC front camera ID-only runtime hardware description");
