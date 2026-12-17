// SPDX-License-Identifier: GPL-2.0-only
/*
 * TB371FC PM8150L (SID5 0xd300) Torch-only OOT LED driver.
 * Uses built-in CONFIG_LEDS_CLASS=y + regmap-spmi + runtime DT overlay
 * (zero vmlinux rebuild, zero flash strobe exposed).
 * Implements full v5 safety contract:
 *  - synchronous tb371fc_torch_sync sysfs endpoint (hardware-confirmed 0/1)
 *  - 50 mA cap on channel 0 (led-sources = <1>), thermal derating check
 *  - ON failure rollback + torch_fault_latched (blocks ON, allows OFF retry)
 *  - 15-minute delayed_work auto-off safety timer
 *  - force-off on suspend, shutdown, and module remove
 */
#include <linux/bitfield.h>
#include <linux/bits.h>
#include <linux/device.h>
#include <linux/leds.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/pm.h>
#include <linux/regmap.h>
#include <linux/spmi.h>
#include <linux/workqueue.h>

#include "tb371fc_torch_dtbo.h"

#define FLASH_TYPE_REG			0x04
#define FLASH_TYPE_VAL			0x18
#define FLASH_SUBTYPE_REG		0x05
#define FLASH_SUBTYPE_3CH_PM8150_VAL	0x04
#define FLASH_SUBTYPE_3CH_PMI8998_VAL	0x03

/* PM8150L 3CH register offsets relative to base (0xd300) */
#define REG_STATUS2			0x09
#define REG_CHAN_TIMER(ch)		(0x40 + (ch))
#define REG_ITARGET(ch)			(0x43 + (ch))
#define REG_MODULE_EN			0x46
#define REG_IRESOLUTION			0x47
#define REG_CHAN_STROBE(ch)		(0x49 + (ch))
#define REG_CHAN_EN			0x4c
#define REG_THERM_THRSH1		0x56
#define REG_THERM_THRSH2		0x57
#define REG_THERM_THRSH3		0x58

#define FLASH_MODULE_EN_BIT		BIT(7)
#define FLASH_IRES_MASK_3CH		GENMASK(1, 0)
#define FLASH_IRES_5MA_VAL_3CH		3
#define TORCH_IRES_UA			5000
#define UA_PER_MA			1000

#define FLASH_STROBE_HW_SW_SEL_BIT	BIT(2)
#define FLASH_HW_STROBE_TRIGGER_SEL_BIT	BIT(1)
#define FLASH_STROBE_POLARITY_BIT	BIT(0)
#define SW_STROBE_CFG			(FIELD_PREP(FLASH_STROBE_HW_SW_SEL_BIT, 0) | \
					 FIELD_PREP(FLASH_HW_STROBE_TRIGGER_SEL_BIT, 0) | \
					 FIELD_PREP(FLASH_STROBE_POLARITY_BIT, 1))

#define FLASH_STS_3CH_OTST1		BIT(0)
#define FLASH_STS_3CH_OTST2		BIT(1)
#define FLASH_STS_3CH_OTST3		BIT(2)

#define TB371FC_TORCH_MAX_MA		50U
#define TB371FC_TORCH_TIMEOUT_MS	(15U * 60U * 1000U)

struct tb371fc_torch_data {
	struct device *dev;
	struct regmap *regmap;
	u32 base;
	u8 chan_id; /* 0-based channel index */
	u32 max_torch_ma;
	struct mutex lock;
	bool torch_fault_latched;
	struct led_classdev cdev;
	struct delayed_work timeout_work;
};

static int torch_reg_read(struct tb371fc_torch_data *d, u16 off, u32 *val)
{
	return regmap_read(d->regmap, d->base + off, val);
}

static int torch_reg_write(struct tb371fc_torch_data *d, u16 off, u32 val)
{
	return regmap_write(d->regmap, d->base + off, val);
}

static int torch_reg_update(struct tb371fc_torch_data *d, u16 off, u32 mask, u32 val)
{
	return regmap_update_bits(d->regmap, d->base + off, mask, val);
}

/* Must be called with d->lock held */
static int torch_check_hw_locked(struct tb371fc_torch_data *d, bool on)
{
	u32 chan_en = 0, mod_en = 0;
	u32 mask = BIT(d->chan_id);
	int rc;

	rc = torch_reg_read(d, REG_CHAN_EN, &chan_en);
	if (rc)
		return rc;
	if (!on && (chan_en & mask))
		return -EIO;
	if (!on && (chan_en & GENMASK(2, 0)))
		return 0; /* other channel active */

	rc = torch_reg_read(d, REG_MODULE_EN, &mod_en);
	if (rc)
		return rc;
	mod_en = !!(mod_en & FLASH_MODULE_EN_BIT);
	if (on)
		return ((chan_en & mask) == mask && mod_en) ? 0 : -EIO;
	return mod_en ? -EIO : 0;
}

/* Must be called with d->lock held */
static int torch_force_off_locked(struct tb371fc_torch_data *d)
{
	u32 mask = BIT(d->chan_id);
	int rc_strobe, rc_en, rc_mod, rc_chk = 0;

	rc_strobe = torch_reg_write(d, REG_CHAN_STROBE(d->chan_id), SW_STROBE_CFG);
	rc_en = torch_reg_update(d, REG_CHAN_EN, mask, 0);
	rc_mod = torch_reg_update(d, REG_MODULE_EN, FLASH_MODULE_EN_BIT, 0);

	if (!rc_strobe && !rc_en && !rc_mod)
		rc_chk = torch_check_hw_locked(d, false);

	if (rc_strobe || rc_en || rc_mod || rc_chk) {
		d->torch_fault_latched = true;
		return rc_strobe ? rc_strobe : (rc_en ? rc_en : (rc_mod ? rc_mod : rc_chk));
	}
	return 0;
}

/* Must be called with d->lock held */
static int torch_enable_locked(struct tb371fc_torch_data *d, u32 current_ma)
{
	u32 sts = 0, itarg_ua, itarget = 0, shift, ires_mask, ires_val;
	u32 mask = BIT(d->chan_id);
	int rc;

	if (d->torch_fault_latched)
		return -EIO;

	rc = torch_force_off_locked(d);
	if (rc)
		return rc;

	current_ma = min(current_ma, d->max_torch_ma);
	if (!current_ma)
		return 0;

	/* Quick over-temp status check without disturbing thermal thresholds */
	rc = torch_reg_read(d, REG_STATUS2, &sts);
	if (rc)
		return rc;
	if (sts & (FLASH_STS_3CH_OTST2 | FLASH_STS_3CH_OTST3)) {
		dev_warn(d->dev, "torch blocked by PMIC thermal status2=0x%02x\n", sts);
		return -EBUSY;
	}

	itarg_ua = current_ma * UA_PER_MA + 1;
	if (itarg_ua > TORCH_IRES_UA)
		itarget = itarg_ua / TORCH_IRES_UA - 1;
	if (itarget > 0x7f)
		itarget = 0x7f;

	rc = torch_reg_write(d, REG_ITARGET(d->chan_id), itarget);
	if (rc)
		goto fail_off;

	shift = d->chan_id * 2;
	ires_mask = FLASH_IRES_MASK_3CH << shift;
	ires_val = FLASH_IRES_5MA_VAL_3CH << shift;
	rc = torch_reg_update(d, REG_IRESOLUTION, ires_mask, ires_val);
	if (rc)
		goto fail_off;

	/* Disable HW 1.28s strobe timer for torch mode; kernel delayed_work bounds runtime */
	rc = torch_reg_write(d, REG_CHAN_TIMER(d->chan_id), 0);
	if (rc)
		goto fail_off;

	rc = torch_reg_update(d, REG_MODULE_EN, FLASH_MODULE_EN_BIT, FLASH_MODULE_EN_BIT);
	if (rc)
		goto fail_off;

	rc = torch_reg_write(d, REG_CHAN_STROBE(d->chan_id), SW_STROBE_CFG);
	if (rc)
		goto fail_off;

	rc = torch_reg_update(d, REG_CHAN_EN, mask, mask);
	if (rc)
		goto fail_off;

	rc = torch_check_hw_locked(d, true);
	if (rc)
		goto fail_off;

	return 0;

fail_off:
	torch_force_off_locked(d);
	return rc;
}

static void tb371fc_torch_timeout_work(struct work_struct *work)
{
	struct tb371fc_torch_data *d =
		container_of(work, struct tb371fc_torch_data, timeout_work.work);

	dev_warn(d->dev, "torch 15-min safety timeout expired, forcing OFF\n");
	mutex_lock(&d->lock);
	torch_force_off_locked(d);
	mutex_unlock(&d->lock);
}

static int tb371fc_torch_brightness_set_blocking(struct led_classdev *cdev,
						 enum led_brightness brightness)
{
	struct tb371fc_torch_data *d = container_of(cdev, struct tb371fc_torch_data, cdev);
	int rc;

	cancel_delayed_work_sync(&d->timeout_work);
	mutex_lock(&d->lock);
	if (brightness == LED_OFF) {
		rc = torch_force_off_locked(d);
	} else {
		u32 ma = (u32)brightness * d->max_torch_ma / LED_FULL;
		if (!ma)
			ma = 5;
		rc = torch_enable_locked(d, ma);
		if (!rc)
			schedule_delayed_work(&d->timeout_work,
					      msecs_to_jiffies(TB371FC_TORCH_TIMEOUT_MS));
	}
	mutex_unlock(&d->lock);
	return rc;
}

static ssize_t tb371fc_torch_sync_show(struct device *dev,
				       struct device_attribute *attr, char *buf)
{
	struct tb371fc_torch_data *d = dev_get_drvdata(dev);
	int rc_on, rc_off;

	if (!d)
		return -ENODEV;

	mutex_lock(&d->lock);
	rc_on = torch_check_hw_locked(d, true);
	if (!rc_on) {
		mutex_unlock(&d->lock);
		return sysfs_emit(buf, "1\n");
	}
	rc_off = torch_check_hw_locked(d, false);
	mutex_unlock(&d->lock);
	if (!rc_off)
		return sysfs_emit(buf, "0\n");
	return -EIO;
}

static ssize_t tb371fc_torch_sync_store(struct device *dev,
					struct device_attribute *attr,
					const char *buf, size_t count)
{
	struct tb371fc_torch_data *d = dev_get_drvdata(dev);
	bool enable;
	int rc;

	if (!d)
		return -ENODEV;

	rc = kstrtobool(buf, &enable);
	if (rc)
		return rc;

	cancel_delayed_work_sync(&d->timeout_work);
	mutex_lock(&d->lock);
	if (!enable) {
		rc = torch_force_off_locked(d);
	} else {
		rc = torch_enable_locked(d, d->max_torch_ma);
		if (!rc)
			schedule_delayed_work(&d->timeout_work,
					      msecs_to_jiffies(TB371FC_TORCH_TIMEOUT_MS));
	}
	mutex_unlock(&d->lock);
	return rc ? rc : count;
}
static DEVICE_ATTR_RW(tb371fc_torch_sync);

static int tb371fc_torch_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct device_node *child;
	struct tb371fc_torch_data *d;
	struct led_init_data init_data = {};
	u32 type = 0, subtype = 0, src = 1, max_ua = 50000;
	int rc;

	d = devm_kzalloc(dev, sizeof(*d), GFP_KERNEL);
	if (!d)
		return -ENOMEM;

	d->dev = dev;
	mutex_init(&d->lock);
	INIT_DELAYED_WORK(&d->timeout_work, tb371fc_torch_timeout_work);

	d->regmap = dev_get_regmap(dev->parent, NULL);
	if (!d->regmap)
		return dev_err_probe(dev, -ENODEV, "Failed to get parent SPMI regmap\n");

	rc = of_property_read_u32(dev->of_node, "reg", &d->base);
	if (rc)
		return dev_err_probe(dev, rc, "Missing reg property\n");

	rc = torch_reg_read(d, FLASH_TYPE_REG, &type);
	if (rc)
		return dev_err_probe(dev, rc, "Failed to read FLASH_TYPE_REG\n");
	rc = torch_reg_read(d, FLASH_SUBTYPE_REG, &subtype);
	if (rc)
		return dev_err_probe(dev, rc, "Failed to read FLASH_SUBTYPE_REG\n");

	dev_info(dev, "PM8150L flash peripheral base=0x%x type=0x%02x subtype=0x%02x\n",
		 d->base, type, subtype);
	if (type != FLASH_TYPE_VAL ||
	    (subtype != FLASH_SUBTYPE_3CH_PM8150_VAL && subtype != FLASH_SUBTYPE_3CH_PMI8998_VAL))
		return dev_err_probe(dev, -ENODEV, "Unsupported flash type=0x%02x subtype=0x%02x\n",
				     type, subtype);

	child = of_get_next_available_child(dev->of_node, NULL);
	if (!child)
		return dev_err_probe(dev, -ENODEV, "No torch LED child node\n");

	of_property_read_u32(child, "led-sources", &src);
	if (src < 1 || src > 3) {
		of_node_put(child);
		return -EINVAL;
	}
	d->chan_id = (u8)(src - 1);

	of_property_read_u32(child, "led-max-microamp", &max_ua);
	d->max_torch_ma = clamp_t(u32, max_ua / UA_PER_MA, 5U, TB371FC_TORCH_MAX_MA);

	/* Ensure LED starts hardware-OFF */
	mutex_lock(&d->lock);
	rc = torch_force_off_locked(d);
	mutex_unlock(&d->lock);
	if (rc) {
		of_node_put(child);
		return dev_err_probe(dev, rc, "Failed to force torch OFF during probe\n");
	}

	platform_set_drvdata(pdev, d);

	d->cdev.max_brightness = LED_FULL;
	d->cdev.brightness_set_blocking = tb371fc_torch_brightness_set_blocking;
	init_data.fwnode = of_fwnode_handle(child);

	rc = devm_led_classdev_register_ext(dev, &d->cdev, &init_data);
	of_node_put(child);
	if (rc)
		return dev_err_probe(dev, rc, "Failed to register torch LED classdev\n");

	rc = device_create_file(dev, &dev_attr_tb371fc_torch_sync);
	if (rc)
		return dev_err_probe(dev, rc, "Failed to create tb371fc_torch_sync\n");

	dev_info(dev, "TB371FC torch ready: led=%s chan=%u max=%umA\n",
		 d->cdev.name, d->chan_id, d->max_torch_ma);
	return 0;
}

static void tb371fc_torch_remove(struct platform_device *pdev)
{
	struct tb371fc_torch_data *d = platform_get_drvdata(pdev);

	if (!d)
		return;
	device_remove_file(&pdev->dev, &dev_attr_tb371fc_torch_sync);
	cancel_delayed_work_sync(&d->timeout_work);
	mutex_lock(&d->lock);
	torch_force_off_locked(d);
	mutex_unlock(&d->lock);
}

static void tb371fc_torch_shutdown(struct platform_device *pdev)
{
	struct tb371fc_torch_data *d = platform_get_drvdata(pdev);

	if (!d)
		return;
	cancel_delayed_work_sync(&d->timeout_work);
	mutex_lock(&d->lock);
	torch_force_off_locked(d);
	mutex_unlock(&d->lock);
}

static int tb371fc_torch_suspend(struct device *dev)
{
	struct tb371fc_torch_data *d = dev_get_drvdata(dev);

	if (!d)
		return 0;
	cancel_delayed_work_sync(&d->timeout_work);
	mutex_lock(&d->lock);
	torch_force_off_locked(d);
	mutex_unlock(&d->lock);
	return 0;
}

static DEFINE_SIMPLE_DEV_PM_OPS(tb371fc_torch_pm_ops, tb371fc_torch_suspend, NULL);

static const struct of_device_id tb371fc_torch_match[] = {
	{ .compatible = "qcom,pm8150l-flash-led" },
	{ }
};
MODULE_DEVICE_TABLE(of, tb371fc_torch_match);

static struct platform_driver tb371fc_torch_driver = {
	.probe = tb371fc_torch_probe,
	.remove = tb371fc_torch_remove,
	.shutdown = tb371fc_torch_shutdown,
	.driver = {
		.name = "tb371fc-torch-led",
		.of_match_table = tb371fc_torch_match,
		.pm = pm_sleep_ptr(&tb371fc_torch_pm_ops),
	},
};

static int tb371fc_torch_ovcs_id = -1;
static struct spmi_device *tb371fc_pmic4_sdev;
static struct spmi_device *tb371fc_pmic5_sdev;

static int tb371fc_register_pmic_spmi(const char *path, u8 usid, const char *devname,
				      struct spmi_device **out)
{
	struct device_node *spmi_np, *pmic_np;
	struct platform_device *spmi_pdev;
	struct device *ctrl_dev, *existing;
	struct spmi_controller *ctrl;
	struct spmi_device *sdev;
	int rc;

	pmic_np = of_find_node_by_path(path);
	if (!pmic_np)
		return -ENODEV;

	spmi_np = of_find_node_by_path("/soc@0/spmi@c440000");
	if (!spmi_np) {
		of_node_put(pmic_np);
		return -ENODEV;
	}
	spmi_pdev = of_find_device_by_node(spmi_np);
	of_node_put(spmi_np);
	if (!spmi_pdev) {
		of_node_put(pmic_np);
		return -ENODEV;
	}

	ctrl_dev = device_find_child_by_name(&spmi_pdev->dev, "spmi-0");
	put_device(&spmi_pdev->dev);
	if (!ctrl_dev) {
		of_node_put(pmic_np);
		return -ENODEV;
	}

	existing = device_find_child_by_name(ctrl_dev, devname);
	if (existing) {
		put_device(existing);
		put_device(ctrl_dev);
		of_node_put(pmic_np);
		return 0;
	}

	ctrl = to_spmi_controller(ctrl_dev);
	sdev = spmi_device_alloc(ctrl);
	put_device(ctrl_dev);
	if (IS_ERR(sdev)) {
		of_node_put(pmic_np);
		return PTR_ERR(sdev);
	}

	sdev->usid = usid;
	sdev->dev.of_node = pmic_np;
	device_set_node(&sdev->dev, of_fwnode_handle(pmic_np));
	rc = spmi_device_add(sdev);
	if (rc) {
		spmi_device_put(sdev);
		of_node_put(pmic_np);
		return rc;
	}

	*out = sdev;
	pr_info("tb371fc_torch: registered SPMI device %s for %s\n", devname, path);
	return 0;
}

static void tb371fc_unregister_pmic_spmi(struct spmi_device **sdevp)
{
	if (*sdevp) {
		struct device_node *np = (*sdevp)->dev.of_node;

		spmi_device_remove(*sdevp);
		spmi_device_put(*sdevp);
		*sdevp = NULL;
		if (np)
			of_node_put(np);
	}
}

static int __init tb371fc_torch_init(void)
{
	struct device_node *existing;
	int rc;

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return -ENODEV;

	existing = of_find_node_by_path("/soc@0/spmi@c440000/pmic@5/led-controller@d300");
	if (existing) {
		of_node_put(existing);
	} else {
		rc = of_overlay_fdt_apply(tb371fc_torch_dtbo, tb371fc_torch_dtbo_len,
					  &tb371fc_torch_ovcs_id, NULL);
		if (rc) {
			pr_err("tb371fc_torch: of_overlay_fdt_apply failed: %d\n", rc);
			return rc;
		}
		pr_info("tb371fc_torch: applied pmic@5/led-controller@d300 overlay id=%d\n",
			tb371fc_torch_ovcs_id);
	}

	rc = platform_driver_register(&tb371fc_torch_driver);
	if (rc)
		goto err_ov;

	rc = tb371fc_register_pmic_spmi("/soc@0/spmi@c440000/pmic@4", 4, "0-04",
					&tb371fc_pmic4_sdev);
	if (rc) {
		pr_err("tb371fc_torch: register pmic@4 spmi failed: %d\n", rc);
		goto err_drv;
	}

	rc = tb371fc_register_pmic_spmi("/soc@0/spmi@c440000/pmic@5", 5, "0-05",
					&tb371fc_pmic5_sdev);
	if (rc) {
		pr_err("tb371fc_torch: register pmic@5 spmi failed: %d\n", rc);
		goto err_pmic4;
	}
	return 0;

err_pmic4:
	tb371fc_unregister_pmic_spmi(&tb371fc_pmic4_sdev);
err_drv:
	platform_driver_unregister(&tb371fc_torch_driver);
err_ov:
	if (tb371fc_torch_ovcs_id >= 0) {
		of_overlay_remove(&tb371fc_torch_ovcs_id);
		tb371fc_torch_ovcs_id = -1;
	}
	return rc;
}

static void __exit tb371fc_torch_exit(void)
{
	tb371fc_unregister_pmic_spmi(&tb371fc_pmic5_sdev);
	tb371fc_unregister_pmic_spmi(&tb371fc_pmic4_sdev);
	platform_driver_unregister(&tb371fc_torch_driver);
	if (tb371fc_torch_ovcs_id >= 0) {
		of_overlay_remove(&tb371fc_torch_ovcs_id);
		tb371fc_torch_ovcs_id = -1;
	}
}

module_init(tb371fc_torch_init);
module_exit(tb371fc_torch_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TB371FC PM8150L torch-only LED driver with sync readback & safety guard");
