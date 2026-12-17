// SPDX-License-Identifier: GPL-2.0-only
/*
 * Copyright (c) 2018-2021, The Linux Foundation. All rights reserved.
 * Lenovo TB371FC (spinel) PS5169 USB 3.1 / DisplayPort Type-C Re-Driver driver
 * reconstructed to match stock kernel register sequences and extcon behavior.
 */

#include <linux/module.h>
#include <linux/i2c.h>
#include <linux/slab.h>
#include <linux/extcon.h>
#include <linux/power_supply.h>
#include <linux/usb/ch9.h>
#include <linux/regmap.h>
#include <linux/delay.h>
#include <linux/of.h>
#include <linux/notifier.h>

/* priority: INT_MAX >= x >= 0 */
#define NOTIFIER_PRIORITY		1

#define REDRIVER_REG_MAX		0xff

#define CHIP_ID1_REG			0xad
#define CHIP_ID2_REG			0xac
#define CHIP_REV1_REG			0xae
#define CHIP_REV2_REG			0xaf

/* for type c cable */
enum plug_orientation {
	ORIENTATION_NONE,
	ORIENTATION_CC1,
	ORIENTATION_CC2,
};

/*
 * Three Modes of Operations:
 *  - One/Two ports of USB 3.1 Gen1/Gen2 (Default Mode)
 *  - Four lanes of DisplayPort 1.4
 *  - Two lanes of DisplayPort 1.4 + One port of USB 3.1 Gen1/Gen2
 */
enum operation_mode {
	OP_MODE_USB = 0,
	OP_MODE_DP = 1,
	OP_MODE_USB_AND_DP = 2,
};

struct ps5169_reg_val {
	u8 reg;
	u8 val;
	u8 delay;
};

struct ssusb_redriver {
	struct device *dev;
	struct regmap *regmap;
	struct i2c_client *client;

	struct work_struct config_work;
	struct workqueue_struct *redriver_wq;

	struct power_supply *usb_psy;
	bool host_active;
	bool vbus_active;
	bool is_usb3;
	enum plug_orientation typec_orientation;
	enum operation_mode op_mode;

	struct extcon_dev *extcon_usb;
	struct extcon_dev *extcon_dp;
	struct notifier_block vbus_nb;
	struct notifier_block id_nb;
	struct notifier_block dp_nb;

	struct notifier_block panic_nb;

	u8 chip_id[4];
	long err_state;
};

static bool redriver_exist;

static const struct ps5169_reg_val ps5169_default_seq[] = {
	{ 0x9d, 0x80, 0 },
	{ 0x00, 0x00, 10 },
	{ 0x9d, 0x00, 0 },
	{ 0x40, 0x80, 0 },
	{ 0x04, 0x44, 0 },
	{ 0xa0, 0x02, 0 },
	{ 0x51, 0x87, 0 },
	{ 0x50, 0x20, 0 },
	{ 0x54, 0x11, 0 },
	{ 0x5d, 0x66, 0 },
	{ 0x52, 0x50, 0 },
	{ 0x55, 0x00, 0 },
	{ 0x56, 0x00, 0 },
	{ 0x57, 0x00, 0 },
	{ 0x58, 0x00, 0 },
	{ 0x59, 0x00, 0 },
	{ 0x5a, 0x00, 0 },
	{ 0x5b, 0x00, 0 },
	{ 0x5e, 0x06, 0 },
	{ 0x5f, 0x00, 0 },
	{ 0x60, 0x00, 0 },
	{ 0x61, 0x03, 0 },
	{ 0x65, 0x40, 0 },
	{ 0x66, 0x00, 0 },
	{ 0x67, 0x03, 0 },
	{ 0x75, 0x0c, 0 },
	{ 0x77, 0x00, 0 },
	{ 0x78, 0x7c, 0 },
};

static const struct ps5169_reg_val ps5169_USB_seq[] = {
	{ 0x40, 0xc0, 0 },
	{ 0x8d, 0x01, 0 },
	{ 0x90, 0x01, 0 },
};

static const struct ps5169_reg_val ps5169_USB_FLIP_seq[] = {
	{ 0x40, 0xd0, 0 },
	{ 0x8d, 0x01, 0 },
	{ 0x90, 0x01, 0 },
};

static const struct ps5169_reg_val ps5169_USB_remove_seq[] = {
	{ 0x40, 0x80, 0 },
	{ 0x8d, 0x00, 0 },
	{ 0x90, 0x00, 0 },
};

static const struct ps5169_reg_val ps5169_DP_seq[] = {
	{ 0x40, 0xa0, 0 },
	{ 0xa0, 0x00, 0 },
	{ 0xa1, 0x04, 0 },
};

static const struct ps5169_reg_val ps5169_DP_FLIP_seq[] = {
	{ 0x40, 0xb0, 0 },
	{ 0xa0, 0x00, 0 },
	{ 0xa1, 0x04, 0 },
};

static const struct ps5169_reg_val ps5169_DP_remove_seq[] = {
	{ 0x40, 0x80, 0 },
	{ 0xa0, 0x02, 0 },
	{ 0xa1, 0x00, 0 },
};

static const struct ps5169_reg_val ps5169_USB_AND_DP_seq[] = {
	{ 0x40, 0xe0, 0 },
	{ 0x8d, 0x01, 0 },
	{ 0x90, 0x01, 0 },
	{ 0xa0, 0x00, 0 },
	{ 0xa1, 0x04, 0 },
};

static const struct ps5169_reg_val ps5169_USB_AND_DP_FLIP_seq[] = {
	{ 0x40, 0xf0, 0 },
	{ 0x8d, 0x01, 0 },
	{ 0x90, 0x01, 0 },
	{ 0xa0, 0x00, 0 },
	{ 0xa1, 0x04, 0 },
};

static const struct ps5169_reg_val ps5169_USB_AND_DP_remove_seq[] = {
	{ 0x40, 0x80, 0 },
	{ 0xa0, 0x02, 0 },
	{ 0x8d, 0x00, 0 },
	{ 0x90, 0x00, 0 },
	{ 0xa1, 0x00, 0 },
};

bool get_redriver_exist(void)
{
	return redriver_exist;
}

static int ps5169_write_seq(struct ssusb_redriver *redriver,
			    const struct ps5169_reg_val *seq, size_t count,
			    const char *caller)
{
	size_t i;
	int ret = -EINVAL;

	for (i = 0; i < count; i++) {
		if (seq[i].delay) {
			msleep(seq[i].delay);
			continue;
		}
		ret = regmap_write(redriver->regmap, seq[i].reg, seq[i].val);
		if (ret < 0) {
			dev_err(redriver->dev,
				"writing reg 0x%02x failure\n", seq[i].reg);
			dev_err(redriver->dev,
				"%s error: reg=0x%02x, value = 0x%02x\n",
				caller, seq[i].reg, seq[i].val);
		}
	}

	return ret;
}

static void ssusb_redriver_gen_dev_set(struct ssusb_redriver *redriver, bool on)
{
	int ret = -EINVAL;

	switch (redriver->op_mode) {
	case OP_MODE_USB:
		if (!on) {
			ret = ps5169_write_seq(redriver, ps5169_USB_remove_seq,
					       ARRAY_SIZE(ps5169_USB_remove_seq),
					       "redriver_set_USB_mode");
		} else if (redriver->typec_orientation == ORIENTATION_CC1) {
			ret = ps5169_write_seq(redriver, ps5169_USB_seq,
					       ARRAY_SIZE(ps5169_USB_seq),
					       "redriver_set_USB_mode");
		} else if (redriver->typec_orientation == ORIENTATION_CC2) {
			ret = ps5169_write_seq(redriver, ps5169_USB_FLIP_seq,
					       ARRAY_SIZE(ps5169_USB_FLIP_seq),
					       "redriver_set_USB_mode");
		} else {
			dev_err(redriver->dev, "%s:%d unknow cc orientation\n",
				"redriver_set_USB_mode", __LINE__);
			goto err_exit;
		}
		break;
	case OP_MODE_DP:
		if (!on) {
			ret = ps5169_write_seq(redriver, ps5169_DP_remove_seq,
					       ARRAY_SIZE(ps5169_DP_remove_seq),
					       "redriver_set_DP_mode");
		} else if (redriver->typec_orientation == ORIENTATION_CC1) {
			ret = ps5169_write_seq(redriver, ps5169_DP_seq,
					       ARRAY_SIZE(ps5169_DP_seq),
					       "redriver_set_DP_mode");
		} else if (redriver->typec_orientation == ORIENTATION_CC2) {
			ret = ps5169_write_seq(redriver, ps5169_DP_FLIP_seq,
					       ARRAY_SIZE(ps5169_DP_FLIP_seq),
					       "redriver_set_DP_mode");
		} else {
			dev_err(redriver->dev, "%s:%d unknow cc orientation\n",
				"redriver_set_DP_mode", __LINE__);
			goto err_exit;
		}
		break;
	case OP_MODE_USB_AND_DP:
		if (!on) {
			ret = ps5169_write_seq(redriver, ps5169_USB_AND_DP_remove_seq,
					       ARRAY_SIZE(ps5169_USB_AND_DP_remove_seq),
					       "redriver_set_USB_AND_DP_mode");
		} else if (redriver->typec_orientation == ORIENTATION_CC1) {
			ret = ps5169_write_seq(redriver, ps5169_USB_AND_DP_seq,
					       ARRAY_SIZE(ps5169_USB_AND_DP_seq),
					       "redriver_set_USB_AND_DP_mode");
		} else if (redriver->typec_orientation == ORIENTATION_CC2) {
			ret = ps5169_write_seq(redriver, ps5169_USB_AND_DP_FLIP_seq,
					       ARRAY_SIZE(ps5169_USB_AND_DP_FLIP_seq),
					       "redriver_set_USB_AND_DP_mode");
		} else {
			dev_err(redriver->dev, "%s:%d unknow cc orientation\n",
				"redriver_set_USB_AND_DP_mode", __LINE__);
			goto err_exit;
		}
		break;
	default:
		dev_err(redriver->dev,
			"Error: op mode: %d, vbus: %d, host: %d.\n",
			redriver->op_mode, redriver->vbus_active,
			redriver->host_active);
		goto err_exit;
	}

	if (ret < 0)
		goto err_exit;

	return;

err_exit:
	dev_err(redriver->dev,
		"failure to (%s) the redriver chip, op mode: %d, vbus: %d, host: %d.\n",
		on ? "ENABLE" : "DISABLE",
		redriver->op_mode, redriver->vbus_active,
		redriver->host_active);
}

static void ssusb_redriver_config_work(struct work_struct *w)
{
	struct ssusb_redriver *redriver = container_of(w,
			struct ssusb_redriver, config_work);
	struct extcon_dev *edev = NULL;
	union extcon_property_value val;
	unsigned int extcon_id = EXTCON_NONE;
	int ret = 0;

	edev = redriver->extcon_usb;

	if (redriver->vbus_active)
		extcon_id = EXTCON_USB;
	else if (redriver->host_active)
		extcon_id = EXTCON_USB_HOST;

	if (edev && (extcon_id != EXTCON_NONE) &&
	    extcon_get_state(edev, extcon_id)) {
		ret = extcon_get_property(edev, extcon_id,
					  EXTCON_PROP_USB_SS, &val);
		if (!ret)
			redriver->is_usb3 = (val.intval != 0);
		else
			redriver->is_usb3 = true;

		if (redriver->is_usb3 || (redriver->op_mode != OP_MODE_USB)) {
			ret = extcon_get_property(edev, extcon_id,
						  EXTCON_PROP_USB_TYPEC_POLARITY,
						  &val);
			if (!ret)
				redriver->typec_orientation = val.intval ?
					ORIENTATION_CC2 : ORIENTATION_CC1;
			else if (redriver->op_mode == OP_MODE_USB)
				redriver->typec_orientation = ORIENTATION_NONE;
			else
				dev_err(redriver->dev,
					"fail to get orientation when has DP.\n");

			ssusb_redriver_gen_dev_set(redriver, true);
		} else {
			ssusb_redriver_gen_dev_set(redriver, false);
		}
	} else if (redriver->op_mode != OP_MODE_USB) {
		ssusb_redriver_gen_dev_set(redriver, true);
	} else {
		redriver->op_mode = OP_MODE_USB;
		ssusb_redriver_gen_dev_set(redriver, false);
	}
}

static int ssusb_redriver_dp_notifier(struct notifier_block *nb,
				      unsigned long dp_lane, void *ptr)
{
	struct ssusb_redriver *redriver = container_of(nb,
			struct ssusb_redriver, dp_nb);
	enum operation_mode op_mode;

	switch (dp_lane) {
	case 0:
		op_mode = OP_MODE_USB;
		break;
	case 2:
		op_mode = OP_MODE_USB_AND_DP;
		break;
	case 4:
		op_mode = OP_MODE_DP;
		break;
	default:
		return 0;
	}

	if (redriver->op_mode == op_mode)
		return 0;

	redriver->op_mode = op_mode;
	queue_work(redriver->redriver_wq, &redriver->config_work);

	return 0;
}

static int ssusb_redriver_vbus_notifier(struct notifier_block *nb,
					unsigned long event, void *ptr)
{
	struct ssusb_redriver *redriver = container_of(nb,
			struct ssusb_redriver, vbus_nb);
	bool vbus_active = (event != 0);

	if (redriver->vbus_active == vbus_active)
		return NOTIFY_DONE;

	redriver->vbus_active = vbus_active;
	queue_work(redriver->redriver_wq, &redriver->config_work);

	return NOTIFY_DONE;
}

static int ssusb_redriver_id_notifier(struct notifier_block *nb,
				      unsigned long event, void *ptr)
{
	struct ssusb_redriver *redriver = container_of(nb,
			struct ssusb_redriver, id_nb);
	bool host_active = (event != 0);

	if (redriver->host_active == host_active)
		return NOTIFY_DONE;

	redriver->host_active = host_active;
	queue_work(redriver->redriver_wq, &redriver->config_work);

	return NOTIFY_DONE;
}

static int ssusb_redriver_extcon_register(struct ssusb_redriver *redriver)
{
	struct device_node *node = redriver->dev->of_node;
	struct extcon_dev *edev;
	int ret = 0;

	if (!of_find_property(node, "extcon", NULL)) {
		dev_err(redriver->dev, "failed to get extcon for redriver\n");
		return 0;
	}

	edev = extcon_get_edev_by_phandle(redriver->dev, 0);
	if (IS_ERR(edev) && PTR_ERR(edev) != -ENODEV) {
		dev_err(redriver->dev, "failed to get phandle for redriver\n");
		return PTR_ERR(edev);
	}

	if (!IS_ERR(edev)) {
		redriver->extcon_usb = edev;

		redriver->vbus_nb.notifier_call = ssusb_redriver_vbus_notifier;
		redriver->vbus_nb.priority = NOTIFIER_PRIORITY;
		ret = extcon_register_notifier(edev, EXTCON_USB,
					       &redriver->vbus_nb);
		if (ret < 0) {
			dev_err(redriver->dev,
				"failed to register notifier for redriver\n");
			return ret;
		}

		redriver->id_nb.notifier_call = ssusb_redriver_id_notifier;
		redriver->id_nb.priority = NOTIFIER_PRIORITY;
		ret = extcon_register_notifier(edev, EXTCON_USB_HOST,
					       &redriver->id_nb);
		if (ret < 0) {
			dev_err(redriver->dev,
				"failed to register notifier for USB-HOST\n");
			goto err;
		}
	}

	edev = NULL;
	if (of_count_phandle_with_args(node, "extcon", NULL) > 1) {
		edev = extcon_get_edev_by_phandle(redriver->dev, 1);
		if (IS_ERR(edev) && PTR_ERR(edev) != -ENODEV) {
			ret = PTR_ERR(edev);
			goto err1;
		}
	}

	if (!IS_ERR_OR_NULL(edev)) {
		redriver->extcon_dp = edev;
		redriver->dp_nb.notifier_call = ssusb_redriver_dp_notifier;
		redriver->dp_nb.priority = NOTIFIER_PRIORITY;
		ret = extcon_register_blocking_notifier(edev, EXTCON_DISP_DP,
							&redriver->dp_nb);
		if (ret < 0) {
			dev_err(redriver->dev,
				"failed to register blocking notifier\n");
			goto err1;
		}
	}

	if (redriver->extcon_usb) {
		if (extcon_get_state(redriver->extcon_usb, EXTCON_USB))
			ssusb_redriver_vbus_notifier(&redriver->vbus_nb, true,
						     redriver->extcon_usb);
		else if (extcon_get_state(redriver->extcon_usb, EXTCON_USB_HOST))
			ssusb_redriver_id_notifier(&redriver->id_nb, true,
						   redriver->extcon_usb);
	}

	return 0;

err1:
	if (redriver->extcon_usb)
		extcon_unregister_notifier(redriver->extcon_usb,
					   EXTCON_USB_HOST, &redriver->id_nb);
err:
	if (redriver->extcon_usb)
		extcon_unregister_notifier(redriver->extcon_usb,
					   EXTCON_USB, &redriver->vbus_nb);
	return ret;
}

static int ssusb_redriver_panic_notifier(struct notifier_block *this,
					 unsigned long event, void *ptr)
{
	struct ssusb_redriver *redriver = container_of(this,
			struct ssusb_redriver, panic_nb);

	pr_err("%s: op mode: %d, vbus: %d, host: %d\n", __func__,
	       redriver->op_mode, redriver->vbus_active,
	       redriver->host_active);

	return NOTIFY_OK;
}

static const struct regmap_config redriver_regmap = {
	.max_register = REDRIVER_REG_MAX,
	.reg_bits = 8,
	.val_bits = 8,
};

static int ps5169_read_chip_id(struct ssusb_redriver *redriver)
{
	static const u8 id_regs[4] = {
		CHIP_ID1_REG, CHIP_ID2_REG, CHIP_REV1_REG, CHIP_REV2_REG,
	};
	unsigned int val;
	size_t i;
	int ret;

	for (i = 0; i < ARRAY_SIZE(id_regs); i++) {
		ret = regmap_read(redriver->regmap, id_regs[i], &val);
		if (ret < 0) {
			dev_err(redriver->dev,
				"reading reg 0x%02x failure\n", id_regs[i]);
			return ret;
		}
		redriver->chip_id[i] = val & 0xff;
	}

	dev_err(redriver->dev,
		"get chip id: id_1 = 0x%02x, id_2 = 0x%02x, revision_1 = 0x%02x, revision_2 = 0x%02x\n",
		redriver->chip_id[0], redriver->chip_id[1],
		redriver->chip_id[2], redriver->chip_id[3]);

	return 0;
}

static int redriver_i2c_probe(struct i2c_client *client,
			      const struct i2c_device_id *dev_id)
{
	struct ssusb_redriver *redriver;
	union power_supply_propval pval = {0};
	int ret;

	redriver = devm_kzalloc(&client->dev, sizeof(*redriver), GFP_KERNEL);
	if (!redriver)
		return -ENOMEM;

	INIT_WORK(&redriver->config_work, ssusb_redriver_config_work);

	redriver->redriver_wq = alloc_ordered_workqueue("redriver_wq",
							WQ_HIGHPRI);
	if (!redriver->redriver_wq) {
		dev_err(&client->dev,
			"%s: Unable to create workqueue redriver_wq\n",
			__func__);
		return -ENOMEM;
	}

	redriver->dev = &client->dev;
	redriver->regmap = devm_regmap_init_i2c(client, &redriver_regmap);
	if (IS_ERR(redriver->regmap)) {
		ret = PTR_ERR(redriver->regmap);
		dev_err(&client->dev,
			"Failed to allocate register map: %d\n", ret);
		goto destroy_wq;
	}

	redriver->client = client;
	i2c_set_clientdata(client, redriver);

	ret = ps5169_read_chip_id(redriver);
	if (ret < 0) {
		ret = -EINVAL;
		dev_err(&client->dev, "Failed to get chip id: %d\n", ret);
		goto destroy_wq;
	}

	redriver_exist = true;

	ret = ps5169_write_seq(redriver, ps5169_default_seq,
			       ARRAY_SIZE(ps5169_default_seq),
			       "redriver_i2c_probe");
	if (ret < 0)
		goto destroy_wq;

	redriver->host_active = false;
	redriver->op_mode = OP_MODE_USB;

	redriver->usb_psy = power_supply_get_by_name("usb");
	if (!redriver->usb_psy) {
		dev_warn(&client->dev, "Could not get usb power_supply\n");
		redriver->err_state = -EINVAL;
	} else {
		power_supply_get_property(redriver->usb_psy,
					  POWER_SUPPLY_PROP_PRESENT, &pval);
		if (!pval.intval)
			ssusb_redriver_gen_dev_set(redriver, false);
	}

	ret = ssusb_redriver_extcon_register(redriver);
	if (ret)
		goto put_psy;

	redriver->panic_nb.notifier_call = ssusb_redriver_panic_notifier;
	atomic_notifier_chain_register(&panic_notifier_list,
				       &redriver->panic_nb);

	return 0;

put_psy:
	if (redriver->usb_psy)
		power_supply_put(redriver->usb_psy);

destroy_wq:
	destroy_workqueue(redriver->redriver_wq);
	return ret;
}

static int redriver_i2c_remove(struct i2c_client *client)
{
	struct ssusb_redriver *redriver = i2c_get_clientdata(client);

	atomic_notifier_chain_unregister(&panic_notifier_list,
					 &redriver->panic_nb);

	if (redriver->extcon_dp)
		extcon_unregister_blocking_notifier(redriver->extcon_dp,
						    EXTCON_DISP_DP,
						    &redriver->dp_nb);
	if (redriver->extcon_usb) {
		extcon_unregister_notifier(redriver->extcon_usb,
					   EXTCON_USB_HOST, &redriver->id_nb);
		extcon_unregister_notifier(redriver->extcon_usb,
					   EXTCON_USB, &redriver->vbus_nb);
	}

	if (redriver->usb_psy)
		power_supply_put(redriver->usb_psy);

	destroy_workqueue(redriver->redriver_wq);

	return 0;
}

static int __maybe_unused redriver_i2c_suspend(struct device *dev)
{
	struct i2c_client *client = to_i2c_client(dev);
	struct ssusb_redriver *redriver = i2c_get_clientdata(client);

	if ((!redriver->vbus_active && !redriver->host_active &&
	     redriver->op_mode != OP_MODE_DP) ||
	    (redriver->host_active &&
	     redriver->op_mode == OP_MODE_USB_AND_DP))
		ssusb_redriver_gen_dev_set(redriver, false);

	flush_workqueue(redriver->redriver_wq);

	return 0;
}

static int __maybe_unused redriver_i2c_resume(struct device *dev)
{
	struct i2c_client *client = to_i2c_client(dev);
	struct ssusb_redriver *redriver = i2c_get_clientdata(client);

	if (redriver->host_active &&
	    redriver->op_mode == OP_MODE_USB_AND_DP)
		ssusb_redriver_gen_dev_set(redriver, true);

	flush_workqueue(redriver->redriver_wq);

	return 0;
}

static SIMPLE_DEV_PM_OPS(redriver_i2c_pm, redriver_i2c_suspend,
			 redriver_i2c_resume);

static void redriver_i2c_shutdown(struct i2c_client *client)
{
}

static const struct of_device_id redriver_match_table[] = {
	{ .compatible = "hq_redriver,ps5169", },
	{ },
};

static const struct i2c_device_id redriver_i2c_id[] = {
	{ "ssusb redriver", 0 },
	{ },
};
MODULE_DEVICE_TABLE(i2c, redriver_i2c_id);

static struct i2c_driver redriver_i2c_driver = {
	.driver = {
		.name		= "ssusb redriver",
		.of_match_table	= redriver_match_table,
		.pm		= &redriver_i2c_pm,
	},
	.probe		= redriver_i2c_probe,
	.remove		= redriver_i2c_remove,
	.shutdown	= redriver_i2c_shutdown,
	.id_table	= redriver_i2c_id,
};

module_i2c_driver(redriver_i2c_driver);

MODULE_DESCRIPTION("PS5169 USB Super Speed Linear Re-Driver Driver");
MODULE_LICENSE("GPL v2");
