// SPDX-License-Identifier: GPL-2.0-only
/* Read-only adapter for SMB5 firmware-managed power. Never configures charging. */
#include <linux/device.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/power_supply.h>
#include <linux/spmi.h>
#include <linux/workqueue.h>

static struct device *ctl;
static struct spmi_device *pm;
static struct power_supply *psy;
static struct delayed_work watch;
static int last=-1, last_status=-1;
static enum power_supply_property props[] = { POWER_SUPPLY_PROP_ONLINE };
static int detect(void)
{
 u8 plugin=0, path=0;
 int r=spmi_ext_register_readl(pm,0x1310,&plugin,1);
 if(r) return r;
 r=spmi_ext_register_readl(pm,0x110b,&path,1);
 if(r) return r;
 return !!(plugin & BIT(4)) && (path & (BIT(6)|BIT(4)|BIT(0))) == (BIT(4)|BIT(0));
}
static int get(struct power_supply *p, enum power_supply_property prop, union power_supply_propval *v)
{
 int online;
 if (prop!=POWER_SUPPLY_PROP_ONLINE) return -EINVAL;
 online=detect();
 if (online<0) return online;
 v->intval=online;
 return 0;
}
static const struct power_supply_desc supply = {
 .name="pm8150b-usb-observed", .type=POWER_SUPPLY_TYPE_USB,
 .properties=props, .num_properties=ARRAY_SIZE(props), .get_property=get,
};
static void sample(struct work_struct *w)
{
 int v=detect();
 union power_supply_propval state;
 struct power_supply *fg=power_supply_get_by_name("mm8013");
 int status=-1;
 if(fg) {
  if(!power_supply_get_property(fg,POWER_SUPPLY_PROP_STATUS,&state)) status=state.intval;
  power_supply_put(fg);
 }
 if(v!=last || status!=last_status) {
  last=v;
  last_status=status;
  power_supply_changed(psy);
 }
 schedule_delayed_work(&watch,msecs_to_jiffies(2000));
}
static int __init bring_up(void)
{
 struct device_node *node=of_find_node_by_path("/soc@0/spmi@c440000");
 struct platform_device *pdev;
 struct power_supply_config cfg={};
 u8 type=0;
 int ret;
 if (!node) return -ENODEV;
 pdev=of_find_device_by_node(node);
 of_node_put(node);
 if (!pdev) return -ENODEV;
 ctl=device_find_child_by_name(&pdev->dev,"spmi-0");
 put_device(&pdev->dev);
 if (!ctl) return -ENODEV;
 pm=spmi_device_alloc(to_spmi_controller(ctl));
 if (IS_ERR(pm)) { ret=PTR_ERR(pm); goto release_ctl; }
 pm->usid=2;
 ret=spmi_ext_register_readl(pm,0x1004,&type,1);
 if(ret || type!=2) { if(!ret) ret=-ENODEV; goto release_pm; }
 ret=detect();
 if(ret<0) goto release_pm;
 psy=power_supply_register(ctl,&supply,&cfg);
 if(IS_ERR(psy)) { ret=PTR_ERR(psy); goto release_pm; }
 INIT_DELAYED_WORK(&watch,sample);
 schedule_delayed_work(&watch,0);
 return 0;
release_pm:
 spmi_device_put(pm);
release_ctl:
 put_device(ctl);
 return ret;
}
static void __exit bridge_exit(void)
{
 cancel_delayed_work_sync(&watch);
 power_supply_unregister(psy);
 spmi_device_put(pm);
 put_device(ctl);
}
module_init(bring_up); module_exit(bridge_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC read-only hardware USB power reporting bridge");
