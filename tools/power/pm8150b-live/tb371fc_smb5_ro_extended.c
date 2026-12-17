// SPDX-License-Identifier: GPL-2.0-only
#include <linux/device.h>
#include <linux/module.h>
#include <linux/of_platform.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/spmi.h>

static const u16 offsets[] = { 0x1004, 0x1006, 0x1007, 0x100b, 0x1010,
  0x1042, 0x1061, 0x1070, 0x1208, 0x1306, 0x1307, 0x1308, 0x1310, 0x1340,
  0x1370, 0x1506, 0x1508, 0x1610, 0x100d, 0x1090, 0x1108, 0x110a, 0x110b, 0x1380 };

static int __init get_smb5(void)
{
 struct device_node *node = of_find_node_by_path("/soc@0/spmi@c440000");
 struct platform_device *pdev;
 struct device *dev;
 struct spmi_device *pm;
 int i;
 if (!node) return -ENODEV;
 pdev=of_find_device_by_node(node);
 of_node_put(node);
 if (!pdev) return -ENODEV;
 dev=device_find_child_by_name(&pdev->dev,"spmi-0");
 put_device(&pdev->dev);
 if (!dev) return -ENODEV;
 pm=spmi_device_alloc(to_spmi_controller(dev));
 if (IS_ERR(pm)) {
  put_device(dev);
  return PTR_ERR(pm);
 }
 pm->usid=2;
 for (i=0; i<ARRAY_SIZE(offsets); i++) {
  u8 val=0;
  int ret=spmi_ext_register_readl(pm,offsets[i],&val,1);
  pr_info("TB371FC_SMB5_RO reg=%04x val=%02x rc=%d\n",offsets[i],val,ret);
  if (ret) break;
 }
 spmi_device_put(pm);
 put_device(dev);
 return 0;
}
static void __exit done(void) {}
module_init(get_smb5); module_exit(done);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC one-shot immutable charger snapshot");
