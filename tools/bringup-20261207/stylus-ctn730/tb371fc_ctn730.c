// SPDX-License-Identifier: GPL-2.0-only
/*
 * Lenovo TB371FC (SM8250) NXP CTN730 Magnetic Stylus WLC Driver (Bringup)
 *
 * Hardware verified on TB371FC:
 *   - NXP CTN730 on i2c-1 (984000.i2c) @ 0x28
 *   - Stock DTBO: rst-gpios=<tlmm 84>, enable-gpios=<tlmm 160>, irq=<tlmm 111>
 */

#include <linux/i2c.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/power_supply.h>

#define DRV_NAME "tb371fc_ctn730"

static int i2c_bus = 1;
module_param(i2c_bus, int, 0444);
MODULE_PARM_DESC(i2c_bus, "I2C bus number for CTN730 when auto-attaching (default 1)");

struct tb371fc_ctn730 {
	struct i2c_client *client;
	struct power_supply *psy;
	bool present;
};

static struct i2c_client *g_auto_client;

static enum power_supply_property ctn730_props[] = {
	POWER_SUPPLY_PROP_ONLINE,
	POWER_SUPPLY_PROP_PRESENT,
	POWER_SUPPLY_PROP_STATUS,
};

static int ctn730_get_prop(struct power_supply *psy,
			   enum power_supply_property psp,
			   union power_supply_propval *val)
{
	struct tb371fc_ctn730 *chip = power_supply_get_drvdata(psy);

	switch (psp) {
	case POWER_SUPPLY_PROP_ONLINE:
		val->intval = 0;
		return 0;
	case POWER_SUPPLY_PROP_PRESENT:
		val->intval = chip->present ? 1 : 0;
		return 0;
	case POWER_SUPPLY_PROP_STATUS:
		val->intval = POWER_SUPPLY_STATUS_NOT_CHARGING;
		return 0;
	default:
		return -EINVAL;
	}
}

static const struct power_supply_desc ctn730_psy_desc = {
	.name = "ctn730-stylus-wlc",
	.type = POWER_SUPPLY_TYPE_WIRELESS,
	.properties = ctn730_props,
	.num_properties = ARRAY_SIZE(ctn730_props),
	.get_property = ctn730_get_prop,
};

static int tb371fc_ctn730_probe(struct i2c_client *client)
{
	struct tb371fc_ctn730 *chip;
	struct power_supply_config psy_cfg = {};
	u8 buf[4] = {};
	int rc;

	chip = devm_kzalloc(&client->dev, sizeof(*chip), GFP_KERNEL);
	if (!chip)
		return -ENOMEM;

	chip->client = client;
	i2c_set_clientdata(client, chip);

	/* Verify physical I2C responsiveness without disturbing controller state */
	rc = i2c_master_recv(client, buf, 1);
	if (rc < 0) {
		dev_err(&client->dev, "CTN730 I2C probe read failed: %d\n", rc);
		return rc;
	}
	chip->present = true;

	psy_cfg.drv_data = chip;
	chip->psy = devm_power_supply_register(&client->dev,
					       &ctn730_psy_desc, &psy_cfg);
	if (IS_ERR(chip->psy)) {
		dev_warn(&client->dev, "power_supply register failed: %ld\n",
			 PTR_ERR(chip->psy));
		chip->psy = NULL;
	}

	dev_info(&client->dev,
		 "NXP CTN730 magnetic stylus WLC probed on %s @ 0x%02x (probe_byte=0x%02x)\n",
		 dev_name(&client->adapter->dev), client->addr, buf[0]);
	return 0;
}

static const struct of_device_id tb371fc_ctn730_of_match[] = {
	{ .compatible = "nxp,ctn730" },
	{ }
};
MODULE_DEVICE_TABLE(of, tb371fc_ctn730_of_match);

static const struct i2c_device_id tb371fc_ctn730_id[] = {
	{ "tb371fc-ctn730", 0 },
	{ }
};
MODULE_DEVICE_TABLE(i2c, tb371fc_ctn730_id);

static struct i2c_driver tb371fc_ctn730_driver = {
	.driver = {
		.name = DRV_NAME,
		.of_match_table = tb371fc_ctn730_of_match,
	},
	.probe = tb371fc_ctn730_probe,
	.id_table = tb371fc_ctn730_id,
};

static int __init tb371fc_ctn730_init(void)
{
	struct i2c_adapter *adap;
	struct i2c_board_info info = {};
	int rc;

	rc = i2c_add_driver(&tb371fc_ctn730_driver);
	if (rc)
		return rc;

	adap = i2c_get_adapter(i2c_bus);
	if (adap) {
		strscpy(info.type, "tb371fc-ctn730", sizeof(info.type));
		info.addr = 0x28;
		g_auto_client = i2c_new_client_device(adap, &info);
		if (IS_ERR(g_auto_client)) {
			pr_info(DRV_NAME ": auto-attach skipped (%ld)\n",
				PTR_ERR(g_auto_client));
			g_auto_client = NULL;
		}
		i2c_put_adapter(adap);
	}
	return 0;
}

static void __exit tb371fc_ctn730_exit(void)
{
	if (g_auto_client) {
		i2c_unregister_device(g_auto_client);
		g_auto_client = NULL;
	}
	i2c_del_driver(&tb371fc_ctn730_driver);
}

module_init(tb371fc_ctn730_init);
module_exit(tb371fc_ctn730_exit);

MODULE_AUTHOR("TB371FC ACK 6.18 Porting");
MODULE_DESCRIPTION("NXP CTN730 Magnetic Stylus WLC Driver for TB371FC");
MODULE_LICENSE("GPL");
