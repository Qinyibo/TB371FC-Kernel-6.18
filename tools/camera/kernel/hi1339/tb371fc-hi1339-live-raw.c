// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/of.h>
#include "fixed-dtbo.h"
static bool armed;
module_param(armed,bool,0400);
static int overlay;
static int __init start(void)
{
 struct device_node *s,*p,*rail;
 u32 uv=0;
 int ret;
 if (!armed || !of_machine_is_compatible("lenovo,tb371fc"))
  return -EPERM;
 s=of_find_node_by_path("/soc@0/cci@ac50000/i2c-bus@0/camera@20");
 p=of_find_node_by_path("/soc@0/camss@ac6a000/ports/port@1");
 rail=of_find_node_by_path("/soc@0/rsc@18200000/regulators-tb371fc-front/ldo2");
 if (rail)
  of_property_read_u32(rail,"regulator-min-microvolt",&uv);
 ret=(!s||!p||uv!=1104000||of_get_child_count(s)||of_get_child_count(p)||
     !of_device_is_compatible(s,"lenovo,tb371fc-hi1339-id")) ? -EINVAL : 0;
 of_node_put(rail);
 of_node_put(p);
 of_node_put(s);
 if (ret)
  return ret;
 ret=of_overlay_fdt_apply(fixed_dtbo,sizeof(fixed_dtbo),&overlay,NULL);
 pr_info("TB371FC_HI1339_RAW_GRAPH rc=%d cookie=%d\n",ret,overlay);
 if (ret && overlay>0)
  of_overlay_remove(&overlay);
 return ret;
}
module_init(start);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC front camera temporary CSI graph");
