// SPDX-License-Identifier: GPL-2.0-only
/*
 * Qualcomm PM8150B (SMB5) Switch-Mode Battery Charger driver
 *
 * Register layout verified against stock TB371FC PM8150B regmap readback:
 *   0x1006 CHGR_BATTERY_CHARGER_STATUS_1  (bits 2:0 charger FSM state)
 *   0x1042 CHGR_CHARGING_ENABLE_CMD       (bit 0 enable)
 *   0x1061 CHGR_FAST_CHARGE_CURRENT_CFG   (50 mA / LSB)
 *   0x1070 CHGR_FLOAT_VOLTAGE_CFG         (3600 mV + 10 mV / LSB)
 *   0x1307 USBIN_APSD_STATUS              (bit 4 enum done)
 *   0x1308 USBIN_APSD_RESULT_STATUS       (bits 6:0 source type)
 *   0x1310 USBIN_INT_RT_STS               (bit 4 USBIN_PLUGIN_RT_STS)
 *   0x1370 USBIN_CURRENT_LIMIT_CFG        (50 mA / LSB)
 *   0x1506 TYPEC_SNK_STATUS               (Rp current level)
 */

#include <linux/bits.h>
#include <linux/iio/consumer.h>
#include <linux/interrupt.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/power_supply.h>
#include <linux/regmap.h>

#define SMB5_CHGR_STATUS_1		0x006
#define SMB5_CHG_STATUS_MASK		GENMASK(2, 0)
#define SMB5_CHG_TRICKLE		0
#define SMB5_CHG_PRE			1
#define SMB5_CHG_FAST			2
#define SMB5_CHG_FULLON			3
#define SMB5_CHG_TAPER			4
#define SMB5_CHG_TERMINATE		5
#define SMB5_CHG_INHIBIT		6
#define SMB5_CHG_DISABLE		7

#define SMB5_CHGR_FCC_CFG		0x061
#define SMB5_CHGR_FV_CFG		0x070
#define SMB5_FV_BASE_UV			3600000
#define SMB5_FV_STEP_UV			10000
#define SMB5_CURR_STEP_UA		50000

#define SMB5_USBIN_APSD_RESULT		0x308
#define SMB5_APSD_SDP_BIT		BIT(0)
#define SMB5_APSD_OCP_BIT		BIT(1)
#define SMB5_APSD_FLOAT_BIT		BIT(2)
#define SMB5_APSD_CDP_BIT		BIT(3)
#define SMB5_APSD_DCP_BIT		BIT(4)

#define SMB5_USBIN_INT_RT_STS		0x310
#define SMB5_USBIN_PLUGIN_BIT		BIT(4)

#define SMB5_USBIN_ICL_CFG		0x370
#define SMB5_ICL_MIN_UA			500000
#define SMB5_ICL_MAX_UA			3000000

#define SMB5_TYPEC_SNK_STATUS		0x506
#define SMB5_SNK_RP_STD_BIT		BIT(1)
#define SMB5_SNK_RP_MED_BIT		BIT(2)
#define SMB5_SNK_RP_HIGH_BIT		BIT(3)

struct pm8150b_chg {
	struct device *dev;
	struct regmap *regmap;
	struct power_supply *psy;
	struct iio_channel *usbin_v;
	struct iio_channel *usbin_i;
	u32 base;
};

static int pm8150b_read_reg(struct pm8150b_chg *chg, u32 offset, unsigned int *val)
{
	return regmap_read(chg->regmap, chg->base + offset, val);
}

static int pm8150b_get_online(struct pm8150b_chg *chg, int *online)
{
	unsigned int val;
	int ret = pm8150b_read_reg(chg, SMB5_USBIN_INT_RT_STS, &val);

	if (ret)
		return ret;
	*online = !!(val & SMB5_USBIN_PLUGIN_BIT);
	return 0;
}

static int pm8150b_get_status(struct pm8150b_chg *chg, int *status)
{
	unsigned int val;
	int online = 0, ret;

	ret = pm8150b_get_online(chg, &online);
	if (ret)
		return ret;
	if (!online) {
		*status = POWER_SUPPLY_STATUS_DISCHARGING;
		return 0;
	}

	ret = pm8150b_read_reg(chg, SMB5_CHGR_STATUS_1, &val);
	if (ret)
		return ret;

	switch (val & SMB5_CHG_STATUS_MASK) {
	case SMB5_CHG_TRICKLE:
	case SMB5_CHG_PRE:
	case SMB5_CHG_FAST:
	case SMB5_CHG_FULLON:
	case SMB5_CHG_TAPER:
		*status = POWER_SUPPLY_STATUS_CHARGING;
		break;
	case SMB5_CHG_TERMINATE:
	case SMB5_CHG_INHIBIT:
		*status = POWER_SUPPLY_STATUS_FULL;
		break;
	case SMB5_CHG_DISABLE:
	default:
		*status = POWER_SUPPLY_STATUS_NOT_CHARGING;
		break;
	}
	return 0;
}

static int pm8150b_get_usb_type(struct pm8150b_chg *chg, int *usb_type)
{
	unsigned int val;
	int online = 0, ret;

	ret = pm8150b_get_online(chg, &online);
	if (ret)
		return ret;
	if (!online) {
		*usb_type = POWER_SUPPLY_USB_TYPE_UNKNOWN;
		return 0;
	}

	ret = pm8150b_read_reg(chg, SMB5_USBIN_APSD_RESULT, &val);
	if (!ret) {
		if (val & SMB5_APSD_DCP_BIT) {
			*usb_type = POWER_SUPPLY_USB_TYPE_DCP;
			return 0;
		}
		if (val & SMB5_APSD_CDP_BIT) {
			*usb_type = POWER_SUPPLY_USB_TYPE_CDP;
			return 0;
		}
		if (val & SMB5_APSD_SDP_BIT) {
			*usb_type = POWER_SUPPLY_USB_TYPE_SDP;
			return 0;
		}
	}

	ret = pm8150b_read_reg(chg, SMB5_TYPEC_SNK_STATUS, &val);
	if (!ret && (val & (SMB5_SNK_RP_STD_BIT | SMB5_SNK_RP_MED_BIT | SMB5_SNK_RP_HIGH_BIT))) {
		*usb_type = POWER_SUPPLY_USB_TYPE_C;
		return 0;
	}

	*usb_type = POWER_SUPPLY_USB_TYPE_SDP;
	return 0;
}

static int pm8150b_chg_get_prop(struct power_supply *psy,
				enum power_supply_property psp,
				union power_supply_propval *val)
{
	struct pm8150b_chg *chg = power_supply_get_drvdata(psy);
	unsigned int reg;
	int ret, v;

	switch (psp) {
	case POWER_SUPPLY_PROP_ONLINE:
		return pm8150b_get_online(chg, &val->intval);
	case POWER_SUPPLY_PROP_STATUS:
		return pm8150b_get_status(chg, &val->intval);
	case POWER_SUPPLY_PROP_USB_TYPE:
		return pm8150b_get_usb_type(chg, &val->intval);
	case POWER_SUPPLY_PROP_VOLTAGE_NOW:
		if (IS_ERR_OR_NULL(chg->usbin_v))
			return -ENODATA;
		ret = iio_read_channel_processed(chg->usbin_v, &v);
		if (ret < 0)
			return ret;
		val->intval = v;
		return 0;
	case POWER_SUPPLY_PROP_CURRENT_NOW:
		if (IS_ERR_OR_NULL(chg->usbin_i))
			return -ENODATA;
		ret = iio_read_channel_processed(chg->usbin_i, &v);
		if (ret < 0)
			return ret;
		val->intval = v;
		return 0;
	case POWER_SUPPLY_PROP_INPUT_CURRENT_LIMIT:
	case POWER_SUPPLY_PROP_CURRENT_MAX:
		ret = pm8150b_read_reg(chg, SMB5_USBIN_ICL_CFG, &reg);
		if (ret)
			return ret;
		val->intval = reg * SMB5_CURR_STEP_UA;
		return 0;
	case POWER_SUPPLY_PROP_VOLTAGE_MAX:
		val->intval = 5000000;
		return 0;
	case POWER_SUPPLY_PROP_CONSTANT_CHARGE_CURRENT_MAX:
		ret = pm8150b_read_reg(chg, SMB5_CHGR_FCC_CFG, &reg);
		if (ret)
			return ret;
		val->intval = reg * SMB5_CURR_STEP_UA;
		return 0;
	case POWER_SUPPLY_PROP_CONSTANT_CHARGE_VOLTAGE_MAX:
		ret = pm8150b_read_reg(chg, SMB5_CHGR_FV_CFG, &reg);
		if (ret)
			return ret;
		val->intval = SMB5_FV_BASE_UV + reg * SMB5_FV_STEP_UV;
		return 0;
	default:
		return -EINVAL;
	}
}

static int pm8150b_chg_set_prop(struct power_supply *psy,
				enum power_supply_property psp,
				const union power_supply_propval *val)
{
	struct pm8150b_chg *chg = power_supply_get_drvdata(psy);
	u32 ua, reg;

	if (psp != POWER_SUPPLY_PROP_INPUT_CURRENT_LIMIT)
		return -EINVAL;

	ua = clamp_t(int, val->intval, SMB5_ICL_MIN_UA, SMB5_ICL_MAX_UA);
	reg = ua / SMB5_CURR_STEP_UA;
	return regmap_write(chg->regmap, chg->base + SMB5_USBIN_ICL_CFG, reg);
}

static int pm8150b_chg_is_writeable(struct power_supply *psy,
				    enum power_supply_property psp)
{
	return psp == POWER_SUPPLY_PROP_INPUT_CURRENT_LIMIT;
}

static irqreturn_t pm8150b_chg_irq(int irq, void *data)
{
	struct pm8150b_chg *chg = data;

	power_supply_changed(chg->psy);
	return IRQ_HANDLED;
}

static const enum power_supply_property pm8150b_chg_props[] = {
	POWER_SUPPLY_PROP_ONLINE,
	POWER_SUPPLY_PROP_STATUS,
	POWER_SUPPLY_PROP_USB_TYPE,
	POWER_SUPPLY_PROP_VOLTAGE_NOW,
	POWER_SUPPLY_PROP_CURRENT_NOW,
	POWER_SUPPLY_PROP_VOLTAGE_MAX,
	POWER_SUPPLY_PROP_CURRENT_MAX,
	POWER_SUPPLY_PROP_INPUT_CURRENT_LIMIT,
	POWER_SUPPLY_PROP_CONSTANT_CHARGE_CURRENT_MAX,
	POWER_SUPPLY_PROP_CONSTANT_CHARGE_VOLTAGE_MAX,
};

static const struct power_supply_desc pm8150b_chg_desc = {
	.name = "pm8150b-usb",
	.type = POWER_SUPPLY_TYPE_USB,
	.usb_types = BIT(POWER_SUPPLY_USB_TYPE_UNKNOWN) |
		     BIT(POWER_SUPPLY_USB_TYPE_SDP) |
		     BIT(POWER_SUPPLY_USB_TYPE_CDP) |
		     BIT(POWER_SUPPLY_USB_TYPE_DCP) |
		     BIT(POWER_SUPPLY_USB_TYPE_C),
	.properties = pm8150b_chg_props,
	.num_properties = ARRAY_SIZE(pm8150b_chg_props),
	.get_property = pm8150b_chg_get_prop,
	.set_property = pm8150b_chg_set_prop,
	.property_is_writeable = pm8150b_chg_is_writeable,
};

static int pm8150b_chg_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct power_supply_config psy_cfg = {};
	struct pm8150b_chg *chg;
	static const char *const irq_names[] = {
		"usbin-plugin", "chg-state-change", "usbin-icl-change",
	};
	int i, irq, ret;

	chg = devm_kzalloc(dev, sizeof(*chg), GFP_KERNEL);
	if (!chg)
		return -ENOMEM;

	chg->dev = dev;
	chg->regmap = dev_get_regmap(dev->parent, NULL);
	if (!chg->regmap)
		return dev_err_probe(dev, -ENODEV, "Failed to get parent regmap\n");

	ret = of_property_read_u32(dev->of_node, "reg", &chg->base);
	if (ret)
		return ret;

	chg->usbin_v = devm_iio_channel_get(dev, "usbin_v");
	if (IS_ERR(chg->usbin_v)) {
		if (PTR_ERR(chg->usbin_v) == -EPROBE_DEFER)
			return -EPROBE_DEFER;
		chg->usbin_v = NULL;
	}

	chg->usbin_i = devm_iio_channel_get(dev, "usbin_i");
	if (IS_ERR(chg->usbin_i)) {
		if (PTR_ERR(chg->usbin_i) == -EPROBE_DEFER)
			return -EPROBE_DEFER;
		chg->usbin_i = NULL;
	}

	psy_cfg.drv_data = chg;
	psy_cfg.fwnode = dev_fwnode(dev);
	chg->psy = devm_power_supply_register(dev, &pm8150b_chg_desc, &psy_cfg);
	if (IS_ERR(chg->psy))
		return dev_err_probe(dev, PTR_ERR(chg->psy), "Failed to register power_supply\n");

	for (i = 0; i < ARRAY_SIZE(irq_names); i++) {
		irq = platform_get_irq_byname_optional(pdev, irq_names[i]);
		if (irq < 0)
			continue;
		ret = devm_request_threaded_irq(dev, irq, NULL, pm8150b_chg_irq,
						IRQF_ONESHOT, irq_names[i], chg);
		if (ret)
			dev_warn(dev, "Failed to request IRQ %s: %d\n", irq_names[i], ret);
	}

	dev_info(dev, "PM8150B SMB5 charger registered at base 0x%x\n", chg->base);
	return 0;
}

static const struct of_device_id pm8150b_chg_match[] = {
	{ .compatible = "qcom,pm8150b-charger" },
	{ }
};
MODULE_DEVICE_TABLE(of, pm8150b_chg_match);

static struct platform_driver pm8150b_chg_driver = {
	.probe = pm8150b_chg_probe,
	.driver = {
		.name = "qcom-pm8150b-charger",
		.of_match_table = pm8150b_chg_match,
	},
};
module_platform_driver(pm8150b_chg_driver);

MODULE_DESCRIPTION("Qualcomm PM8150B SMB5 Charger Driver");
MODULE_LICENSE("GPL");
