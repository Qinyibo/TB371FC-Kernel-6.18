// SPDX-License-Identifier: GPL-2.0
// Static-DT GT9772 rear VCM actuator driver for Lenovo TB371FC (Ofilm S5K4H7).
// Power rail: PMIC C ldoc7 (2.800 V), CCI0 bus 0 addr 0x0c.
#include <linux/delay.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/regulator/consumer.h>
#include <linux/slab.h>
#include <media/v4l2-ctrls.h>
#include <media/v4l2-device.h>
#include <media/v4l2-subdev.h>

struct rear_af {
	struct device *dev;
	struct i2c_client *client;
	struct regulator *vaf;
	struct v4l2_device vdev;
	struct v4l2_subdev sd;
	struct v4l2_ctrl_handler controls;
	struct mutex power;
	unsigned int opens;
	bool removed;
};

static const char af_bus[] = "/soc@0/cci@ac4f000/i2c-bus@0";

static int write_reg(struct rear_af *a, u8 reg, u8 val)
{
	u8 p[] = { reg, val };
	int n = i2c_master_send(a->client, p, sizeof(p));

	return n == sizeof(p) ? 0 : (n < 0 ? n : -EIO);
}

static int read_reg(struct rear_af *a, u8 reg)
{
	u8 v;
	struct i2c_msg m[] = {
		{ .addr = a->client->addr, .len = 1, .buf = &reg },
		{ .addr = a->client->addr, .flags = I2C_M_RD, .len = 1, .buf = &v },
	};
	int n = i2c_transfer(a->client->adapter, m, 2);

	return n == 2 ? v : (n < 0 ? n : -EIO);
}

static int sample(struct rear_af *a)
{
	int h = read_reg(a, 3), l;

	if (h < 0)
		return h;
	l = read_reg(a, 4);
	if (l < 0)
		return l;
	if (h > 3)
		return -ENODEV;
	return (h << 8) | l;
}

static int set_dac(struct rear_af *a, unsigned int val)
{
	u8 p[] = { 3, (u8)(val >> 8), (u8)(val & 255) };
	int n = i2c_master_send(a->client, p, sizeof(p));
	int got;

	if (n != sizeof(p))
		return n < 0 ? n : -EIO;
	usleep_range(1200, 1700);
	got = sample(a);
	if (got < 0)
		return got;
	if (got != (int)val)
		return -EIO;
	return 0;
}

static int motor_open(struct v4l2_subdev *sd, struct v4l2_subdev_fh *fh)
{
	struct rear_af *a = container_of(sd, struct rear_af, sd);
	int rc, disp;

	mutex_lock(&a->power);
	if (a->removed) {
		rc = -ENODEV;
		goto out;
	}
	if (a->opens) {
		a->opens++;
		rc = 0;
		goto out;
	}
	rc = regulator_enable(a->vaf);
	if (rc)
		goto out;
	usleep_range(2500, 3500);
	disp = sample(a);
	if (disp < 0) {
		rc = disp;
		goto off;
	}
	/* Exact original Ofilm S5K4H7 GT9772 configuration */
	rc = write_reg(a, 0xed, 0xab);
	if (rc)
		goto off;
	usleep_range(1000, 1600);
	rc = write_reg(a, 6, 0x88);
	if (!rc)
		rc = write_reg(a, 7, 1);
	if (!rc)
		rc = write_reg(a, 8, 0x28);
	if (rc)
		goto off;
	usleep_range(400, 800);
	rc = set_dac(a, 350);
	if (rc)
		goto off;
	a->opens = 1;
	dev_info(a->dev, "GT9772 opened (startup=%d -> 350)\n", disp);
	goto out;
off:
	regulator_disable(a->vaf);
out:
	mutex_unlock(&a->power);
	return rc;
}

static void motor_park(struct rear_af *a)
{
	set_dac(a, 350);
	usleep_range(5000, 7000);
	regulator_disable(a->vaf);
}

static int motor_close(struct v4l2_subdev *sd, struct v4l2_subdev_fh *fh)
{
	struct rear_af *a = container_of(sd, struct rear_af, sd);

	mutex_lock(&a->power);
	if (a->opens && !--a->opens)
		motor_park(a);
	mutex_unlock(&a->power);
	return 0;
}

static int focus(struct v4l2_ctrl *ctrl)
{
	struct rear_af *a = container_of(ctrl->handler, struct rear_af, controls);
	int rc;

	mutex_lock(&a->power);
	if (a->removed)
		rc = -ENODEV;
	else
		rc = a->opens ? set_dac(a, ctrl->val) : -EHOSTDOWN;
	mutex_unlock(&a->power);
	return rc;
}

static const struct v4l2_subdev_ops motor_ops = {};
static const struct v4l2_subdev_internal_ops life_ops = {
	.open = motor_open,
	.close = motor_close,
};
static const struct v4l2_ctrl_ops foc_ops = { .s_ctrl = focus };

static void motor_free(struct v4l2_device *vdev)
{
	struct rear_af *a = container_of(vdev, struct rear_af, vdev);

	v4l2_ctrl_handler_free(&a->controls);
	kfree(a);
}

static void motor_unregister(struct rear_af *a)
{
	mutex_lock(&a->power);
	a->removed = true;
	if (a->opens) {
		motor_park(a);
		a->opens = 0;
	}
	mutex_unlock(&a->power);

	v4l2_device_unregister_subdev(&a->sd);
	v4l2_device_unregister(&a->vdev);
	v4l2_device_put(&a->vdev);
}

static int motor_probe(struct i2c_client *client)
{
	struct rear_af *a;
	struct device_node *bus;
	int rc;

	bus = of_find_node_by_path(af_bus);
	rc = (bus && client->adapter->dev.of_node == bus && client->addr == 0x0c) ? 0 : -ENODEV;
	of_node_put(bus);
	if (rc)
		return dev_err_probe(&client->dev, rc, "GT9772 not on rear CCI0 bus\n");

	a = kzalloc(sizeof(*a), GFP_KERNEL);
	if (!a)
		return -ENOMEM;
	a->dev = &client->dev;
	a->client = client;
	mutex_init(&a->power);

	a->vaf = devm_regulator_get(a->dev, "vaf");
	if (IS_ERR(a->vaf)) {
		rc = dev_err_probe(a->dev, PTR_ERR(a->vaf), "get vaf supply\n");
		goto free;
	}
	rc = regulator_set_voltage(a->vaf, 2800000, 2800000);
	if (rc) {
		dev_err_probe(a->dev, rc, "set stock VAF 2.800V\n");
		goto free;
	}

	v4l2_i2c_subdev_init(&a->sd, client, &motor_ops);
	strscpy(a->sd.name, "tb371fc-rear-gt9772", sizeof(a->sd.name));
	a->sd.internal_ops = &life_ops;
	a->sd.flags |= V4L2_SUBDEV_FL_HAS_DEVNODE;
	a->sd.entity.function = MEDIA_ENT_F_LENS;

	v4l2_ctrl_handler_init(&a->controls, 1);
	v4l2_ctrl_new_std(&a->controls, &foc_ops, V4L2_CID_FOCUS_ABSOLUTE, 140, 820, 1, 350);
	rc = a->controls.error;
	if (rc)
		goto free_ctrl;
	a->sd.ctrl_handler = &a->controls;
	a->vdev.release = motor_free;

	rc = v4l2_device_register(a->dev, &a->vdev);
	if (rc)
		goto free_ctrl;
	rc = v4l2_device_register_subdev(&a->vdev, &a->sd);
	if (!rc)
		rc = v4l2_device_register_subdev_nodes(&a->vdev);
	if (rc) {
		motor_unregister(a);
		return rc;
	}

	dev_info(a->dev, "GT9772 V4L2 focus node registered (static DT, VAF=2.800V)\n");
	return 0;
free_ctrl:
	v4l2_ctrl_handler_free(&a->controls);
free:
	kfree(a);
	return rc;
}

static void motor_remove(struct i2c_client *client)
{
	struct v4l2_subdev *sd = i2c_get_clientdata(client);
	struct rear_af *a = container_of(sd, struct rear_af, sd);

	motor_unregister(a);
}

static const struct of_device_id motor_match[] = {
	{ .compatible = "lenovo,tb371fc-gt9772" },
	{}
};
MODULE_DEVICE_TABLE(of, motor_match);

static struct i2c_driver motor_driver = {
	.driver = {
		.name = "tb371fc-rear-gt9772",
		.of_match_table = motor_match,
	},
	.probe = motor_probe,
	.remove = motor_remove,
};
module_i2c_driver(motor_driver);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC static-DT Ofilm GT9772 rear focus driver");
