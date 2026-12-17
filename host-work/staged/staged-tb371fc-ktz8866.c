// SPDX-License-Identifier: GPL-2.0-only
/* Paired Lenovo TB371FC KTZ8866 backlight and LCD bias. */

#include <linux/backlight.h>
#include <linux/delay.h>
#include <linux/gpio/consumer.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/regmap.h>

#define KTZ_BRT_LSB		0x04
#define KTZ_BRT_MSB		0x05
#define KTZ_BL_ENABLE		0x08
#define KTZ_BIAS_CONTROL	0x09
#define KTZ_MAX_REGISTER	0x15
#define TB371FC_BL_ENABLE	0x4f
#define TB371FC_BL_MAX		2047

struct tb371fc_backlight {
	struct regmap *primary;
	struct regmap *secondary;
	struct gpio_descs *enable;
	bool powered;
};

static const struct regmap_config tb371fc_regmap = {
	.reg_bits = 8,
	.val_bits = 8,
	.max_register = KTZ_MAX_REGISTER,
};

static void tb371fc_blank(struct tb371fc_backlight *bl)
{
	regmap_write(bl->primary, KTZ_BL_ENABLE, 0);
	regmap_write(bl->secondary, KTZ_BL_ENABLE, 0);
}

static int tb371fc_update_status(struct backlight_device *backlight)
{
	struct tb371fc_backlight *bl = bl_get_data(backlight);
	unsigned int level = backlight_get_brightness(backlight);
	const struct reg_sequence brightness[] = {
		{ KTZ_BRT_LSB, level & 7 },
		{ KTZ_BRT_MSB, level >> 3 },
		{ KTZ_BL_ENABLE, level ? TB371FC_BL_ENABLE : 0 },
	};
	int ret;

	ret = regmap_multi_reg_write(bl->primary, brightness, ARRAY_SIZE(brightness));
	if (!ret)
		ret = regmap_multi_reg_write(bl->secondary, brightness,
					     ARRAY_SIZE(brightness));
	if (ret)
		tb371fc_blank(bl);

	return ret;
}

static const struct backlight_ops tb371fc_backlight_ops = {
	.options = BL_CORE_SUSPENDRESUME,
	.update_status = tb371fc_update_status,
};

static void tb371fc_power_off(void *data)
{
	struct tb371fc_backlight *bl = data;
	unsigned int remaining = bl->enable->ndescs;

	if (bl->powered) {
		tb371fc_blank(bl);
		regmap_write(bl->secondary, KTZ_BIAS_CONTROL, 0x9c);
		usleep_range(5000, 6000);
		regmap_write(bl->secondary, KTZ_BIAS_CONTROL, 0x98);
	}

	while (remaining)
		gpiod_set_value_cansleep(bl->enable->desc[--remaining], 0);
}

static int tb371fc_power_on(struct tb371fc_backlight *bl, unsigned int cfg)
{
	const struct reg_sequence init[] = {
		{ KTZ_BL_ENABLE, 0 }, { 0x02, cfg }, { 0x03, 0xed },
		{ 0x14, 0xaa }, { 0x11, 0x37 }, { 0x15, 0xa5 },
	};
	const struct reg_sequence bias[] = {
		{ 0x0c, 0x2e }, { 0x0d, 0x24 }, { 0x0e, 0x24 },
		{ KTZ_BIAS_CONTROL, 0x9c, 5000 }, { KTZ_BIAS_CONTROL, 0x9e },
	};
	unsigned int index;
	int ret;

	for (index = 0; index < bl->enable->ndescs; index++) {
		ret = gpiod_set_value_cansleep(bl->enable->desc[index], 1);
		if (ret)
			return ret;
	}
	bl->powered = true;
	usleep_range(1000, 2000);

	ret = regmap_multi_reg_write(bl->primary, init, ARRAY_SIZE(init));
	if (ret)
		return ret;

	ret = regmap_multi_reg_write(bl->secondary, init, ARRAY_SIZE(init));
	if (ret)
		return ret;

	return regmap_multi_reg_write(bl->secondary, bias, ARRAY_SIZE(bias));
}

static struct i2c_client *tb371fc_get_secondary(struct i2c_client *primary)
{
	struct device *dev = &primary->dev;
	struct device_node *node;
	struct i2c_adapter *adapter;
	struct i2c_client *secondary;

	node = of_parse_phandle(dev->of_node, "lenovo,secondary-bus", 0);
	if (!node)
		return ERR_PTR(-EINVAL);
	adapter = of_get_i2c_adapter_by_node(node);
	of_node_put(node);
	if (!adapter)
		return ERR_PTR(-EPROBE_DEFER);

	if (adapter == primary->adapter || !adapter->dev.parent)
		secondary = ERR_PTR(-EINVAL);
	else if (!device_link_add(dev, adapter->dev.parent, DL_FLAG_AUTOREMOVE_CONSUMER))
		secondary = ERR_PTR(-ENOMEM);
	else
		secondary = devm_i2c_new_dummy_device(dev, adapter, primary->addr);

	i2c_put_adapter(adapter);
	return secondary;
}

static int tb371fc_backlight_probe(struct i2c_client *client)
{
	struct device *dev = &client->dev;
	const struct backlight_properties props = {
		.type = BACKLIGHT_RAW,
		.scale = BACKLIGHT_SCALE_LINEAR,
		.max_brightness = TB371FC_BL_MAX,
		.brightness = 128,
		.power = BACKLIGHT_POWER_OFF,
	};
	struct tb371fc_backlight *bl;
	struct i2c_client *secondary;
	struct backlight_device *backlight;
	u32 cfg;
	int ret;

	if (client->addr != 0x11)
		return -EINVAL;

	ret = of_property_read_u32(dev->of_node, "lenovo,backlight-config", &cfg);
	if (ret || (cfg != 0xda && cfg != 0xdb))
		return dev_err_probe(dev, -EINVAL, "missing supported panel backlight config\n");

	bl = devm_kzalloc(dev, sizeof(*bl), GFP_KERNEL);
	if (!bl)
		return -ENOMEM;

	secondary = tb371fc_get_secondary(client);
	if (IS_ERR(secondary))
		return dev_err_probe(dev, PTR_ERR(secondary), "failed to get secondary backlight\n");

	bl->primary = devm_regmap_init_i2c(client, &tb371fc_regmap);
	if (IS_ERR(bl->primary))
		return PTR_ERR(bl->primary);
	bl->secondary = devm_regmap_init_i2c(secondary, &tb371fc_regmap);
	if (IS_ERR(bl->secondary))
		return PTR_ERR(bl->secondary);

	bl->enable = devm_gpiod_get_array(dev, "enable", GPIOD_OUT_LOW);
	if (IS_ERR(bl->enable))
		return dev_err_probe(dev, PTR_ERR(bl->enable), "failed to get enables\n");
	if (bl->enable->ndescs != 4)
		return -EINVAL;

	ret = devm_add_action_or_reset(dev, tb371fc_power_off, bl);
	if (ret)
		return ret;

	ret = tb371fc_power_on(bl, cfg);
	if (ret)
		return dev_err_probe(dev, ret, "failed to initialize backlight and bias\n");

	backlight = devm_backlight_device_register(dev, dev_name(dev), dev, bl,
						   &tb371fc_backlight_ops, &props);
	return PTR_ERR_OR_ZERO(backlight);
}

static const struct of_device_id tb371fc_backlight_match[] = {
	{ .compatible = "lenovo,tb371fc-ktz8866" },
	{ }
};
MODULE_DEVICE_TABLE(of, tb371fc_backlight_match);

static struct i2c_driver tb371fc_backlight_driver = {
	.driver = {
		.name = "tb371fc-ktz8866",
		.of_match_table = tb371fc_backlight_match,
	},
	.probe = tb371fc_backlight_probe,
};
module_i2c_driver(tb371fc_backlight_driver);

MODULE_DESCRIPTION("Lenovo TB371FC paired KTZ8866 backlight");
MODULE_LICENSE("GPL");
