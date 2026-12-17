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
	switch (psp) {
	case POWER_SUPPLY_PROP_ONLINE:
		val->intval = 0;
		return 0;
	case POWER_SUPPLY_PROP_PRESENT:
		val->intval = 1;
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
	struct power_supply *psy;
	u8 probe_byte;
	int rc;

	/* Verify physical I2C responsiveness without disturbing controller state */
	rc = i2c_master_recv(client, &probe_byte, sizeof(probe_byte));
	if (rc != 1)
		return dev_err_probe(&client->dev, rc < 0 ? rc : -EIO,
				     "CTN730 I2C probe read returned %d\n", rc);

	psy = devm_power_supply_register(&client->dev, &ctn730_psy_desc, NULL);
	if (IS_ERR(psy))
		return dev_err_probe(&client->dev, PTR_ERR(psy),
				     "failed to register CTN730 power supply\n");

	dev_info(&client->dev,
		 "NXP CTN730 magnetic stylus WLC probed on %s @ 0x%02x (probe_byte=0x%02x)\n",
		 dev_name(&client->adapter->dev), client->addr, probe_byte);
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
