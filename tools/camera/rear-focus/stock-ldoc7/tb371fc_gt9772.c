// SPDX-License-Identifier: GPL-2.0
#include <linux/delay.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>
#include <media/v4l2-ctrls.h>
#include <media/v4l2-device.h>
#include <media/v4l2-subdev.h>
#include "af-dtbo.h"

struct rear_af {
 struct device *dev;
 struct i2c_client *client;
 struct regulator *vaf;
 struct v4l2_device vdev;
 struct v4l2_subdev sd;
 struct v4l2_ctrl_handler controls;
 struct mutex power;
 unsigned int opens;
};
static bool armed;
module_param(armed, bool, 0400);
static bool read_only = true;
module_param(read_only, bool, 0400);
static unsigned int stage;
module_param(stage, uint, 0400);
static int overlay = -1;
static const char af_bus[] = "/soc@0/cci@ac4f000/i2c-bus@0";

static int write_reg(struct rear_af *a, u8 reg, u8 val)
{
 u8 p[] = {reg, val};
 int n = i2c_master_send(a->client, p, sizeof(p));
 return n == sizeof(p) ? 0 : n < 0 ? n : -EIO;
}
static int read_reg(struct rear_af *a, u8 reg)
{
 u8 v;
 struct i2c_msg m[] = {
    { .addr = a->client->addr, .len = 1, .buf = &reg },
    { .addr = a->client->addr, .flags = I2C_M_RD, .len = 1, .buf = &v },
 };
 int n = i2c_transfer(a->client->adapter, m, 2);
 return n == 2 ? v : n < 0 ? n : -EIO;
}
static int sample(struct rear_af *a)
{
 int h = read_reg(a, 3), l;
 if (h < 0) return h;
 l = read_reg(a, 4);
 if (l < 0) return l;
 if (h > 3) return -ENODEV;
 return (h << 8) | l;
}
static int set_dac(struct rear_af *a, unsigned int val)
{
 u8 p[] = {3, val >> 8, val & 255};
 int n = i2c_master_send(a->client, p, sizeof(p));
 int got;
 if (n != sizeof(p)) return n < 0 ? n : -EIO;
 usleep_range(1200, 1700);
 got = sample(a);
 if (got < 0) return got;
 if (got != val) return -EIO;
 dev_info(a->dev, "GT9772 target=%u readback=%d\n", val, got);
 return 0;
}
static int motor_open(struct v4l2_subdev *sd, struct v4l2_subdev_fh *fh)
{
 struct rear_af *a = container_of(sd, struct rear_af, sd);
 int rc, disp;
 mutex_lock(&a->power);
 if (a->opens) { a->opens++; rc = 0; goto out; }
 rc = regulator_enable(a->vaf);
 if (rc) goto out;
 usleep_range(2500, 3500);
 disp = sample(a);
 if (disp < 0) { rc = disp; goto off; }
 // Exact original Ofilm S5K4H7 configuration; no guessed part probing.
 rc = write_reg(a, 0xed, 0xab);
 if (rc) goto off;
 usleep_range(1000, 1600);
 rc = write_reg(a, 6, 0x88);
 if (!rc) rc = write_reg(a, 7, 1);
 if (!rc) rc = write_reg(a, 8, 0x28);
 if (rc) goto off;
 usleep_range(400, 800);
 rc = set_dac(a, 350);
 if (rc) goto off;
 a->opens = 1;
 goto out;
off:
 regulator_disable(a->vaf);
out:
 mutex_unlock(&a->power);
 return rc;
}
static int motor_close(struct v4l2_subdev *sd, struct v4l2_subdev_fh *fh)
{
 struct rear_af *a = container_of(sd, struct rear_af, sd);
 mutex_lock(&a->power);
 if (a->opens && !--a->opens) {
   set_dac(a, 350);
   usleep_range(5000, 7000);
   regulator_disable(a->vaf);
 }
 mutex_unlock(&a->power);
 return 0;
}
static int focus(struct v4l2_ctrl *ctrl)
{
 struct rear_af *a=container_of(ctrl->handler,struct rear_af,controls);
 int rc;
 mutex_lock(&a->power);
 rc = a->opens ? set_dac(a,ctrl->val) : -EHOSTDOWN;
 mutex_unlock(&a->power);
 return rc;
}
static const struct v4l2_subdev_ops motor_ops = {};
static const struct v4l2_subdev_internal_ops life_ops = {.open=motor_open,.close=motor_close};
static const struct v4l2_ctrl_ops foc_ops = {.s_ctrl=focus};
static int motor_probe(struct i2c_client *client)
{
 struct rear_af *a;
 struct device_node *bus;
 int rc, v;
 bus=of_find_node_by_path(af_bus);
 rc=(bus && client->adapter->dev.of_node == bus && client->addr == 0x0c) ? 0 : -ENODEV;
 of_node_put(bus);
 if (rc) return dev_err_probe(&client->dev,rc,"GT9772 not on original rear CCI bus %pOF\n",client->adapter->dev.of_node);
 dev_info(&client->dev,"GT9772 probing original rear bus\n");
 a=devm_kzalloc(&client->dev,sizeof(*a),GFP_KERNEL);
 if (!a) return -ENOMEM;
 a->dev=&client->dev;
 a->client=client;
 mutex_init(&a->power);
 a->vaf=devm_regulator_get(a->dev,"vaf");
 if (IS_ERR(a->vaf)) return PTR_ERR(a->vaf);
 rc=regulator_set_voltage(a->vaf,2800000,2800000);
 if (rc) return dev_err_probe(a->dev,rc,"stock VAF voltage\n");
 if (read_only && !stage) {
   dev_info(a->dev,"GT9772 STAGE0 topology only; no power enable or transfer\n");
   return 0;
 }
 dev_info(a->dev,"GT9772 VAF enable entering\n");
 msleep(20);
 rc=regulator_enable(a->vaf);
 if (rc) return dev_err_probe(a->dev,rc,"stock VAF enable\n");
 dev_info(a->dev,"GT9772 VAF enable returned voltage=%d\n",regulator_get_voltage(a->vaf));
 if (read_only && stage==1) {
   msleep(5);
   rc=regulator_disable(a->vaf);
   dev_info(a->dev,"GT9772 STAGE1 POWER_ONLY completed rc=%d\n",rc);
   return rc;
 }
 msleep(20);
 dev_info(a->dev,"GT9772 CCI read entering\n");
 v=sample(a);
 dev_info(a->dev,"GT9772 CCI read returned %d\n",v);
 regulator_disable(a->vaf);
 if (v < 0) return dev_err_probe(a->dev,v,"GT9772 readback failed\n");
 dev_info(a->dev,"GT9772 read-only ACK, startup focus register=%d stage=%s\n",v,read_only?"read":"control");
 if (read_only) return 0;
 v4l2_i2c_subdev_init(&a->sd,client,&motor_ops);
 strscpy(a->sd.name,"tb371fc-rear-gt9772",sizeof(a->sd.name));
 a->sd.internal_ops=&life_ops;
 a->sd.flags|=V4L2_SUBDEV_FL_HAS_DEVNODE;
 a->sd.entity.function=MEDIA_ENT_F_LENS;
 v4l2_ctrl_handler_init(&a->controls,1);
 v4l2_ctrl_new_std(&a->controls,&foc_ops,V4L2_CID_FOCUS_ABSOLUTE,140,820,1,350);
 rc=a->controls.error;
 if (rc) goto free_ctrl;
 a->sd.ctrl_handler=&a->controls;
 rc=v4l2_device_register(a->dev,&a->vdev);
 if (rc) goto free_ctrl;
 rc=v4l2_device_register_subdev(&a->vdev,&a->sd);
 if (!rc) rc=v4l2_device_register_subdev_nodes(&a->vdev);
 if (rc) goto unreg;
 dev_info(a->dev,"GT9772 V4L2 focus node registered\n");
 return 0;
unreg:
 v4l2_device_unregister(&a->vdev);
free_ctrl:
 v4l2_ctrl_handler_free(&a->controls);
 return rc;
}
static void motor_remove(struct i2c_client *client)
{
 struct v4l2_subdev *sd;
 struct rear_af *a;
 if (read_only) return;
 sd=i2c_get_clientdata(client);
 a=container_of(sd,struct rear_af,sd);
 v4l2_device_unregister(&a->vdev);
 v4l2_ctrl_handler_free(&a->controls);
}
static const struct of_device_id motor_match[] = {{.compatible="lenovo,tb371fc-gt9772"},{}};
static struct i2c_driver motor_driver={
 .driver={.name="tb371fc-rear-gt9772",.of_match_table=motor_match},
 .probe=motor_probe,.remove=motor_remove,
};
static int __init motor_start(void)
{
 struct device_node *n, *r;
 int rc;
 const char *pmic;
 if (!armed || !of_machine_is_compatible("lenovo,tb371fc")) return -EPERM;
 if (stage>2 || (!read_only && stage!=2)) return -EINVAL;
 n=of_find_node_by_path("/soc@0/rsc@18200000/regulators-1");
 if (!n) return -ENODEV;
 rc=of_property_read_string(n,"qcom,pmic-id",&pmic);
 if (rc || strcmp(pmic,"c") || !of_device_is_compatible(n,"qcom,pm8150l-rpmh-regulators")) {
   of_node_put(n);
   return -EINVAL;
 }
 r=of_get_child_by_name(n,"ldo7");
 if (r) {of_node_put(r);of_node_put(n);return -EBUSY;}
 r=of_get_child_by_name(n,"bob");
 rc=(!r || r->phandle!=0xe1 || !of_device_is_available(r)) ? -EINVAL : 0;
 of_node_put(r);
 of_node_put(n);
 if (rc) return rc;
 n=of_find_node_by_path("/soc@0/cci@ac4f000/i2c-bus@0/camera@10");
 if (!n) return -ENODEV;
 rc=of_device_is_compatible(n,"samsung,s5k4h7");
 of_node_put(n);
 if (!rc) return -ENODEV;
 rc=i2c_add_driver(&motor_driver);
 if (rc) return rc;
 rc=of_overlay_fdt_apply(af_dtbo,sizeof(af_dtbo),&overlay,NULL);
 if (rc) {
   if (overlay>0) of_overlay_remove(&overlay);
   i2c_del_driver(&motor_driver);
 }
 return rc;
}
static void __exit motor_stop(void)
{
 if (overlay>0) of_overlay_remove(&overlay);
 i2c_del_driver(&motor_driver);
}
module_init(motor_start);
module_exit(motor_stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC original Ofilm GT9772 rear focus");
