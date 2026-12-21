// SPDX-License-Identifier: GPL-2.0-only
/*
 * Lenovo TB371FC (SM8250) SMB1396 2:1 Charge Pump + USB PD PPS 35W Fast Charger
 *
 * Hardware verified on TB371FC:
 *   - SMB1396 on i2c-16 (888000.i2c) @ 0x34, REVID 0x51/0x35, DIV2_CP subtype 0x79
 *   - PM8150B Type-C / PD 3.0 PPS via tcpm-source-psy-c440000.spmi:pmic@2:typec@1500
 *   - Mitsumi MM8013 fuel gauge via power_supply "mm8013"
 *   - Stock safety envelope: FV_MAX = 4.49V, FCC_MAX = 6.0A, ~35W PPS
 */

#include <linux/delay.h>
#include <linux/i2c.h>
#include <linux/kernel.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/pm_wakeup.h>
#include <linux/power_supply.h>
#include <linux/regmap.h>
#include <linux/sysfs.h>
#include <linux/workqueue.h>

#define DRV_NAME "tb371fc_smb1396_pps"

/* SMB1396 I2C-PMIC registers (16-bit big-endian address, 8-bit value) */
#define SMB1396_REVID_TYPE_REG		0x0104
#define SMB1396_REVID_SUBTYPE_REG	0x0105
#define SMB1396_PERPH0_TYPE_REG		0x2604
#define SMB1396_PERPH0_SUBTYPE_REG	0x2605
#define SMB1396_INPUT_STATUS_REG	0x2609
#define SMB1396_PERPH0_INT_RT_STS	0x2610

#define SMB1396_MISC_SUSPEND_REG	0x2630
#define SMB1396_MISC_SL_SWITCH_EN_REG	0x2631
#define   EN_SLAVE			BIT(1)
#define   EN_SWITCHER			BIT(0)

#define SMB1396_MISC_DIV2_3LVL_CTRL_REG	0x2632
#define   EN_DIV2_CP			BIT(2)

#define SMB1396_MISC_CFG0_REG		0x2634
#define   SW_EN_SWITCHER_BIT		BIT(3)
#define   CFG_DIS_FPF_IREV_BIT		BIT(1)

#define SMB1396_MISC_CFG1_REG		0x2635
#define   OP_MODE_COMBO			0x02

#define SMB1396_PERPH0_MISC_CFG2_REG	0x2636
#define   CFG_TEMP_PIN_ITEMP		BIT(1)

#define SMB1396_NOLOCK_SPARE_REG	0x2637
#define   DIV2_WIN_UV_SEL_BIT		BIT(4)

#define SMB1396_MODE_STATUS_REG		0x2641
#define   PRE_EN_DCDC			BIT(6)
#define   MODE_DIV2_EN			BIT(3)
#define   MODE_DCDC_EN			BIT(0)

#define SMB1396_WIN_STATUS_REG		0x2642
#define   DIV2_WIN_OV			BIT(1)
#define   DIV2_WIN_UV			BIT(0)

#define SMB1396_VIN_STATUS_REG		0x2643
#define   USB_IN_OVLO			BIT(3)
#define   USB_IN_UVLO			BIT(1)

#define SMB1396_FAULT_STATUS_REG	0x2644
#define   FAULT_VOUT_UV_LATCH		BIT(4)
#define   FAULT_DIV2_IREV_LATCH		BIT(2)
#define   FAULT_TEMP_SHDWN		BIT(1)
#define   FAULT_CFLY_HARD_LATCH		BIT(0)

#define SMB1396_ILIM_STATUS_REG		0x2646
#define   DIV2_IN_ILIM			BIT(0)

#define SMB1396_DIV2_PROTECTION_REG	0x2656
#define   DIV2_WIN_OV_SEL_MASK		GENMASK(1, 0)
#define   WIN_OV_500_MV			0x03

#define SMB1396_IIN_SS_DAC_TARGET_REG	0x2669
#define   IIN_SS_DAC_VALUE_MASK		GENMASK(6, 0)
#define   IIN_STEP_MA			50

#define SMB1396_PERPH0_DIV2_REF_CFG	0x2671
#define   CFG_IREV_REF_BIT		BIT(2)

#define SMB1396_SSUPLY_TEMP_CTRL_REG	0x2683
#define   SEL_OUT_TEMP_MAX_MASK		GENMASK(7, 5)
#define   SEL_OUT_VTEMP			(1 << 5)

/* TCPM power_supply online state enum values (from drivers/usb/typec/tcpm/tcpm.c) */
#define TCPM_PSY_OFFLINE		0
#define TCPM_PSY_FIXED_ONLINE		1
#define TCPM_PSY_PPS_ONLINE		2

/* Safety bounds matching TB371FC stock DTBO (FV_MAX=4.49V, FCC_MAX=6.0A) */
#define SAFE_VBAT_MIN_MV		3400
#define SAFE_VBAT_ENTER_MAX_MV		4360
#define SAFE_VBAT_TAPER_MV		4420
#define SAFE_VBAT_CUTOFF_MV		4470
#define SAFE_TEMP_MIN_DECI_C		120	/* 12.0 C */
#define SAFE_TEMP_MAX_DECI_C		435	/* 43.5 C */
#define SAFE_TEMP_CUTOFF_DECI_C		450	/* 45.0 C */
#define SAFE_VBUS_MIN_MV		7000
#define SAFE_VBUS_MAX_MV		10800
#define PPS_STEP_MV			20

/* Opt in only after board qualification. */
static bool enable;
MODULE_PARM_DESC(enable, "Enable SMB1396 2:1 PPS 35W fast charging");

static int target_ibat_ma = 5800;
module_param(target_ibat_ma, int, 0644);
MODULE_PARM_DESC(target_ibat_ma, "Target battery charge current in mA (max 6000)");

static int max_iin_ma = 3600;
module_param(max_iin_ma, int, 0644);
MODULE_PARM_DESC(max_iin_ma, "Max SMB1396 input current limit in mA (max 4000)");

static int i2c_bus = 16;
module_param(i2c_bus, int, 0444);
MODULE_PARM_DESC(i2c_bus, "I2C bus number for SMB1396 when auto-attaching (default 16)");

enum cp_state {
	CP_IDLE = 0,
	CP_STARTING,
	CP_ACTIVE,
	CP_STOPPING,
	CP_COOLDOWN,
};

enum smb_hw_state {
	SMB_HW_UNINIT = 0,
	SMB_HW_INIT_FAILED,
	SMB_HW_READY,
};

struct tb371fc_smb1396 {
	struct i2c_client *client;
	struct regmap *regmap;
	struct mutex lock;
	struct delayed_work poll_work;
	struct power_supply *cp_psy;
	struct wakeup_source *ws;
	bool ws_held;

	enum cp_state state;
	bool switcher_en;
	bool pps_unsupported;
	enum smb_hw_state hw_state;
	bool was_disabled;
	const char *stop_reason;
	int req_vbus_mv;
	int req_ibus_ma;
	int cooldown_ticks;
	int log_ticks;
	int vbus_low_ticks;

	/* Last telemetry for sysfs & logging */
	int last_vbat_mv;
	int last_ibat_ma;
	int last_vbus_mv;
	int last_temp_dc;
	u8 last_mode_sts;
	u8 last_win_sts;
	u8 last_vin_sts;
	u8 last_fault_sts;
	u8 last_ilim_sts;
};

static DEFINE_MUTEX(enable_lock);
static struct i2c_client *g_auto_client;

static int tb371fc_smb1396_set_enable(const char *val,
				      const struct kernel_param *kp)
{
	bool new_enable;
	int rc;

	rc = kstrtobool(val, &new_enable);
	if (rc)
		return rc;
	mutex_lock(&enable_lock);
	enable = new_enable;
	mutex_unlock(&enable_lock);
	return 0;
}

static int tb371fc_smb1396_get_enable(char *buffer,
				      const struct kernel_param *kp)
{
	bool val;

	mutex_lock(&enable_lock);
	val = enable;
	mutex_unlock(&enable_lock);
	return sysfs_emit(buffer, "%d\n", val);
}

static const struct kernel_param_ops tb371fc_smb1396_enable_ops = {
	.set = tb371fc_smb1396_set_enable,
	.get = tb371fc_smb1396_get_enable,
};
module_param_cb(enable, &tb371fc_smb1396_enable_ops, &enable, 0644);

static const struct regmap_config smb1396_regmap_cfg = {
	.reg_bits = 16,
	.val_bits = 8,
	.reg_format_endian = REGMAP_ENDIAN_BIG,
	.max_register = 0x27ff,
};

static int smb_read(struct tb371fc_smb1396 *chip, u16 reg, u8 *val)
{
	unsigned int v = 0;
	int rc = regmap_read(chip->regmap, reg, &v);

	if (!rc)
		*val = (u8)v;
	return rc;
}

static int smb_update(struct tb371fc_smb1396 *chip, u16 reg, u8 mask, u8 val)
{
	return regmap_update_bits(chip->regmap, reg, mask, val);
}

static int smb_set_iin_ma(struct tb371fc_smb1396 *chip, int iin_ma)
{
	u8 val;

	iin_ma = clamp(iin_ma, 500, 4000);
	val = iin_ma / IIN_STEP_MA;
	return smb_update(chip, SMB1396_IIN_SS_DAC_TARGET_REG,
			  IIN_SS_DAC_VALUE_MASK, val);
}

static int smb_set_switcher(struct tb371fc_smb1396 *chip, bool en)
{
	int rc = smb_update(chip, SMB1396_MISC_SL_SWITCH_EN_REG,
			    EN_SWITCHER, en ? EN_SWITCHER : 0);
	if (!rc)
		chip->switcher_en = en;
	return rc;
}

static int smb_identify(struct tb371fc_smb1396 *chip)
{
	u8 rev_type = 0, rev_sub = 0, p0_sub = 0;
	int rc;

	rc = smb_read(chip, SMB1396_REVID_TYPE_REG, &rev_type);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_REVID_SUBTYPE_REG, &rev_sub);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_PERPH0_SUBTYPE_REG, &p0_sub);
	if (rc)
		return rc;

	dev_info(&chip->client->dev,
		 "Detected SMB1396: revid=0x%02x/0x%02x perph0_sub=0x%02x\n",
		 rev_type, rev_sub, p0_sub);

	if (rev_type != 0x51 || p0_sub != 0x79) {
		dev_err(&chip->client->dev, "Unexpected chip ID, aborting\n");
		return -ENODEV;
	}

	return 0;
}

static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode);

static int smb_hw_init_locked(struct tb371fc_smb1396 *chip)
{
	u8 mode;
	int rc;

	/* Ensure switcher is OFF before configuration */
	rc = smb_confirm_switcher_off(chip, &mode);
	if (rc)
		return rc;

	/* Window (Vin/2 - Vout) OV = 500mV, UV = 10mV */
	rc = smb_update(chip, SMB1396_DIV2_PROTECTION_REG,
			DIV2_WIN_OV_SEL_MASK, WIN_OV_500_MV);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_NOLOCK_SPARE_REG,
			DIV2_WIN_UV_SEL_BIT, 0);
	if (rc)
		return rc;

	/* VTEMP output and 200mA IREV protection */
	rc = smb_update(chip, SMB1396_SSUPLY_TEMP_CTRL_REG,
			SEL_OUT_TEMP_MAX_MASK, SEL_OUT_VTEMP);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_PERPH0_MISC_CFG2_REG,
			CFG_TEMP_PIN_ITEMP, 0);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_PERPH0_DIV2_REF_CFG,
			CFG_IREV_REF_BIT, 0);
	if (rc)
		return rc;

	/* DIV2 charge pump mode + register-controlled switcher */
	rc = smb_update(chip, SMB1396_MISC_DIV2_3LVL_CTRL_REG, 0xff, EN_DIV2_CP);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_MISC_CFG1_REG, 0xff, OP_MODE_COMBO);
	if (rc)
		return rc;
	rc = smb_update(chip, SMB1396_MISC_CFG0_REG,
			CFG_DIS_FPF_IREV_BIT | SW_EN_SWITCHER_BIT,
			SW_EN_SWITCHER_BIT);
	if (rc)
		return rc;

	/* Clear USB suspend if set */
	rc = smb_update(chip, SMB1396_MISC_SUSPEND_REG, 0x03, 0x00);
	if (rc)
		return rc;

	rc = smb_set_iin_ma(chip, clamp(max_iin_ma, 1000, 4000));
	return rc;
}

static struct power_supply *find_tcpm_psy(void)
{
	return power_supply_get_by_name(
		"tcpm-source-psy-c440000.spmi:pmic@2:typec@1500");
}

static int psy_get_int(struct power_supply *psy,
		       enum power_supply_property prop, int *out)
{
	union power_supply_propval val = {};
	int rc;

	if (!psy)
		return -ENODEV;
	rc = power_supply_get_property(psy, prop, &val);
	if (!rc)
		*out = val.intval;
	return rc;
}

static int psy_set_int(struct power_supply *psy,
		       enum power_supply_property prop, int v)
{
	union power_supply_propval val = { .intval = v };

	if (!psy)
		return -ENODEV;
	return power_supply_set_property(psy, prop, &val);
}

static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode)
{
	u8 control;
	int rc;

	/* Keep the last known state until the hardware confirms shutdown. */
	rc = smb_update(chip, SMB1396_MISC_SL_SWITCH_EN_REG, EN_SWITCHER, 0);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_MISC_SL_SWITCH_EN_REG, &control);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_MODE_STATUS_REG, mode);
	if (rc)
		return rc;
	if ((control & EN_SWITCHER) || (*mode & PRE_EN_DCDC))
		return -EAGAIN;

	chip->switcher_en = false;
	return 0;
}

static int smb_confirm_fixed_pd(struct power_supply *tcpm_psy, int *online)
{
	int rc;

	rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE, online);
	if (rc)
		return rc;
	if (*online == TCPM_PSY_PPS_ONLINE) {
		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE,
				 TCPM_PSY_FIXED_ONLINE);
		if (rc)
			return rc;
		rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE, online);
		if (rc)
			return rc;
	}
	if (*online == TCPM_PSY_FIXED_ONLINE || *online == TCPM_PSY_OFFLINE)
		return 0;
	return -EAGAIN;
}

static int smb_finish_stop(struct tb371fc_smb1396 *chip,
			   struct power_supply *tcpm_psy)
{
	int online = -1;
	u8 mode = 0;
	int rc;

	rc = smb_confirm_switcher_off(chip, &mode);
	if (rc) {
		dev_err_ratelimited(&chip->client->dev,
				    "PPS stop (%s): switcher off unconfirmed, mode=0x%02x rc=%d\n",
				    chip->stop_reason, mode, rc);
		return rc;
	}

	/* Failed initialization never acquired a PPS contract. */
	if (chip->hw_state == SMB_HW_READY) {
		rc = smb_confirm_fixed_pd(tcpm_psy, &online);
		if (rc) {
			dev_warn_ratelimited(&chip->client->dev,
					     "PPS stop (%s): fixed PD unconfirmed, TCPM online=%d rc=%d\n",
					     chip->stop_reason, online, rc);
			return rc;
		}

		dev_info(&chip->client->dev,
			 "PPS stop confirmed (%s): switcher off, mode=0x%02x, TCPM online=%d\n",
			 chip->stop_reason, mode, online);
		if (online == TCPM_PSY_OFFLINE)
			chip->pps_unsupported = false;
	}
	chip->req_vbus_mv = 0;
	chip->req_ibus_ma = 0;
	chip->vbus_low_ticks = 0;

	if (chip->ws && chip->ws_held) {
		__pm_relax(chip->ws);
		chip->ws_held = false;
	}

	chip->state = chip->cooldown_ticks > 0 ? CP_COOLDOWN : CP_IDLE;
	if (chip->cp_psy)
		power_supply_changed(chip->cp_psy);
	return 0;
}

static int smb_stop_cp(struct tb371fc_smb1396 *chip,
		       struct power_supply *tcpm_psy,
		       const char *reason, int cooldown_ticks)
{
	if (chip->state != CP_STOPPING) {
		chip->state = CP_STOPPING;
		chip->stop_reason = reason;
		chip->cooldown_ticks = cooldown_ticks;
		if (chip->ws && !chip->ws_held) {
			__pm_stay_awake(chip->ws);
			chip->ws_held = true;
		}
	}

	return smb_finish_stop(chip, tcpm_psy);
}

static int smb_read_status(struct tb371fc_smb1396 *chip)
{
	int rc;

	rc = smb_read(chip, SMB1396_VIN_STATUS_REG, &chip->last_vin_sts);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_FAULT_STATUS_REG, &chip->last_fault_sts);
	if (rc)
		return rc;

	rc = smb_read(chip, SMB1396_MODE_STATUS_REG, &chip->last_mode_sts);
	if (rc)
		return rc;
	rc = smb_read(chip, SMB1396_WIN_STATUS_REG, &chip->last_win_sts);
	if (rc)
		return rc;
	return smb_read(chip, SMB1396_ILIM_STATUS_REG, &chip->last_ilim_sts);
}

static void smb_poll_work(struct work_struct *work)
{
	struct tb371fc_smb1396 *chip =
		container_of(work, struct tb371fc_smb1396, poll_work.work);
	struct power_supply *tcpm_psy = NULL;
	struct power_supply *bat_psy = NULL;
	struct power_supply *usb_psy = NULL;
	int tcpm_online = 0, usb_type = 0;
	int vbat_uv = 0, ibat_ua = 0, temp_dc = 250, vbus_uv = 0;
	int src_vmax_uv = 0, src_imax_ua = 0;
	int vbat_mv, ibat_ma, vbus_mv;
	int tgt_ibat, tgt_iin, vmax_mv, new_vbus;
	int rc;

	mutex_lock(&enable_lock);
	mutex_lock(&chip->lock);

	tcpm_psy = find_tcpm_psy();
	if (chip->state == CP_STOPPING) {
		smb_finish_stop(chip, tcpm_psy);
		goto out_resched;
	}

	rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE, &tcpm_online);
	if (rc) {
		if (chip->state == CP_STARTING || chip->state == CP_ACTIVE)
			smb_stop_cp(chip, tcpm_psy, "tcpm_read_err", 10);
		goto out_resched;
	}

	bat_psy = power_supply_get_by_name("mm8013");
	usb_psy = power_supply_get_by_name("pm8150b-usb");

	/* Unplugged: reset pps_unsupported flag for next charger */
	if (tcpm_online == TCPM_PSY_OFFLINE) {
		chip->pps_unsupported = false;
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "unplugged", 0);
		goto out_resched;
	}

	if (!enable) {
		chip->was_disabled = true;
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "disabled_by_param", 0);
		goto out_resched;
	}

	if (chip->hw_state == SMB_HW_INIT_FAILED && chip->was_disabled)
		chip->hw_state = SMB_HW_UNINIT;
	chip->was_disabled = false;

	if (chip->hw_state == SMB_HW_UNINIT) {
		/* Never write a rollback command to an unidentified device. */
		rc = smb_identify(chip);
		if (rc) {
			chip->hw_state = SMB_HW_INIT_FAILED;
			dev_err_ratelimited(&chip->client->dev,
					    "SMB1396 identification failed: %d\n", rc);
			goto out_resched;
		}
		rc = smb_hw_init_locked(chip);
		if (rc) {
			chip->hw_state = SMB_HW_INIT_FAILED;
			smb_stop_cp(chip, tcpm_psy, "init_failed", 0);
			dev_err_ratelimited(&chip->client->dev,
					    "SMB1396 init failed (state=%d): %d\n",
					    chip->hw_state, rc);
			goto out_resched;
		}
		chip->hw_state = SMB_HW_READY;
	}
	if (chip->hw_state != SMB_HW_READY)
		goto out_resched;

	if ((chip->state == CP_STARTING || chip->state == CP_ACTIVE) &&
	    tcpm_online != TCPM_PSY_PPS_ONLINE) {
		smb_stop_cp(chip, tcpm_psy, "pps_contract_lost", 10);
		goto out_resched;
	}

	if (psy_get_int(bat_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW, &vbat_uv) < 0 ||
	    psy_get_int(bat_psy, POWER_SUPPLY_PROP_CURRENT_NOW, &ibat_ua) < 0 ||
	    psy_get_int(bat_psy, POWER_SUPPLY_PROP_TEMP, &temp_dc) < 0) {
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "fg_read_err", 10);
		goto out_resched;
	}
	rc = psy_get_int(usb_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW, &vbus_uv);
	if (rc || vbus_uv <= 0) {
		dev_err_ratelimited(&chip->client->dev, "VBUS unavailable: %d uV rc=%d\n",
				    vbus_uv, rc);
		if (chip->state == CP_ACTIVE || chip->state == CP_STARTING)
			smb_stop_cp(chip, tcpm_psy, "vbus_read_err", 10);
		goto out_resched;
	}

	vbat_mv = vbat_uv / 1000;
	/* This board's MM8013 reports negative current into the battery. */
	ibat_ma = -(ibat_ua / 1000);
	vbus_mv = vbus_uv / 1000;
	chip->last_vbat_mv = vbat_mv;
	chip->last_ibat_ma = ibat_ma;
	chip->last_vbus_mv = vbus_mv;
	chip->last_temp_dc = temp_dc;

	if (chip->state == CP_COOLDOWN) {
		if (--chip->cooldown_ticks <= 0)
			chip->state = CP_IDLE;
		goto out_resched;
	}

	rc = smb_read_status(chip);
	if (rc) {
		if (chip->state != CP_IDLE)
			smb_stop_cp(chip, tcpm_psy, "smb1396_status_read_err", 10);
		goto out_resched;
	}

	if (chip->state == CP_IDLE) {
		if (chip->pps_unsupported)
			goto out_resched;
		rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_USB_TYPE, &usb_type);
		if (rc) {
			dev_err_ratelimited(&chip->client->dev, "USB type unavailable: %d\n", rc);
			goto out_resched;
		}
		if (usb_type != POWER_SUPPLY_USB_TYPE_PD &&
		    usb_type != POWER_SUPPLY_USB_TYPE_PD_PPS)
			goto out_resched;
		if (vbat_mv < SAFE_VBAT_MIN_MV || vbat_mv > SAFE_VBAT_ENTER_MAX_MV)
			goto out_resched;
		if (temp_dc < SAFE_TEMP_MIN_DECI_C || temp_dc > SAFE_TEMP_MAX_DECI_C)
			goto out_resched;

		/* Try activating PPS on TCPM */
		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_ONLINE,
				 TCPM_PSY_PPS_ONLINE);
		if (rc == -EAGAIN || rc == -EBUSY) {
			/* TCPM still completing initial PD negotiation; retry next tick */
			goto out_resched;
		}
		if (rc < 0) {
			dev_info(&chip->client->dev,
				 "Source does not support PPS (rc=%d), staying on Fixed PD\n",
				 rc);
			chip->pps_unsupported = true;
			goto out_resched;
		}
		rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_MAX, &src_vmax_uv);
		if (!rc)
			rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_CURRENT_MAX, &src_imax_ua);
		if (rc || src_vmax_uv / 1000 < SAFE_VBUS_MIN_MV || src_imax_ua < 500000) {
			dev_err_ratelimited(&chip->client->dev,
					    "Invalid PPS limits: %d uV %d uA rc=%d\n",
					    src_vmax_uv, src_imax_ua, rc);
			smb_stop_cp(chip, tcpm_psy, "pps_limits_invalid", 20);
			goto out_resched;
		}
		vmax_mv = min(src_vmax_uv / 1000, SAFE_VBUS_MAX_MV);
		tgt_iin = min(clamp(max_iin_ma, 1000, 4000), src_imax_ua / 1000);

		/* Initial safe PPS voltage: 2 * VBAT + 400mV */
		new_vbus = clamp(2 * vbat_mv + 400, SAFE_VBUS_MIN_MV, vmax_mv);
		new_vbus = (new_vbus / PPS_STEP_MV) * PPS_STEP_MV;

		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_CURRENT_NOW,
				 tgt_iin * 1000);
		if (!rc)
			rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW,
					 new_vbus * 1000);
		if (!rc)
			rc = smb_set_iin_ma(chip, tgt_iin);
		if (rc) {
			dev_err(&chip->client->dev, "PPS setup %d mA %d mV failed: %d\n",
				tgt_iin, new_vbus, rc);
			smb_stop_cp(chip, tcpm_psy, "pps_setup_failed", 20);
			goto out_resched;
		}
		chip->req_vbus_mv = new_vbus;
		chip->req_ibus_ma = tgt_iin;
		chip->state = CP_STARTING;
		chip->log_ticks = 0;
		chip->vbus_low_ticks = 0;
		if (chip->ws && !chip->ws_held) {
			__pm_stay_awake(chip->ws);
			chip->ws_held = true;
		}

		dev_info(&chip->client->dev,
			 "PPS activated: src_max=%dmV/%dmA req=%dmV/%dmA vbat=%dmV temp=%d.%dC\n",
			 src_vmax_uv / 1000, src_imax_ua / 1000,
			 new_vbus, tgt_iin, vbat_mv,
			 temp_dc / 10, abs(temp_dc % 10));
		goto out_resched;
	}

	/* Safety checks for CP_STARTING / CP_ACTIVE */
	if (vbat_mv >= SAFE_VBAT_CUTOFF_MV) {
		smb_stop_cp(chip, tcpm_psy, "vbat_cutoff", 60);
		goto out_resched;
	}
	if (temp_dc >= SAFE_TEMP_CUTOFF_DECI_C || temp_dc < SAFE_TEMP_MIN_DECI_C) {
		smb_stop_cp(chip, tcpm_psy, "temp_out_of_range", 40);
		goto out_resched;
	}
	if (chip->last_fault_sts & (FAULT_TEMP_SHDWN | FAULT_CFLY_HARD_LATCH |
				    FAULT_DIV2_IREV_LATCH)) {
		smb_stop_cp(chip, tcpm_psy, "smb1396_hw_fault", 40);
		goto out_resched;
	}
	if (chip->last_vin_sts & USB_IN_OVLO) {
		smb_stop_cp(chip, tcpm_psy, "smb1396_vin_ovlo", 20);
		goto out_resched;
	}

	if (chip->state == CP_STARTING) {
		/* Verify VBUS settled in 2*VBAT window before enabling switcher */
		if (vbus_mv < 2 * vbat_mv - 100) {
			smb_stop_cp(chip, tcpm_psy, "vbus_not_ready", 20);
			goto out_resched;
		}
		rc = smb_set_switcher(chip, true);
		if (rc < 0) {
			smb_stop_cp(chip, tcpm_psy, "switcher_en_failed", 20);
			goto out_resched;
		}
		chip->state = CP_ACTIVE;
		dev_info(&chip->client->dev,
			 "SMB1396 2:1 switcher ENABLED: vbus=%dmV req=%dmV vbat=%dmV\n",
			 vbus_mv, chip->req_vbus_mv, vbat_mv);
		if (chip->cp_psy)
			power_supply_changed(chip->cp_psy);
		goto out_resched;
	}

	/* CP_ACTIVE closed-loop CC/CV regulation */
	/* Never treat discharge or zero net current as a request to raise VBUS. */
	if (ibat_ma <= 0) {
		smb_stop_cp(chip, tcpm_psy, "no_net_charge", 10);
		goto out_resched;
	}
	if (vbus_mv < 6000) {
		if (++chip->vbus_low_ticks >= 2) {
			smb_stop_cp(chip, tcpm_psy, "vbus_dropped_below_6v", 4);
			goto out_resched;
		}
	} else {
		chip->vbus_low_ticks = 0;
	}

	rc = psy_get_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_MAX, &src_vmax_uv);
	if (rc || src_vmax_uv / 1000 < SAFE_VBUS_MIN_MV ||
	    chip->req_vbus_mv > src_vmax_uv / 1000) {
		dev_err_ratelimited(&chip->client->dev, "PPS voltage limit: %d uV rc=%d\n",
				    src_vmax_uv, rc);
		smb_stop_cp(chip, tcpm_psy, "pps_vmax_invalid", 10);
		goto out_resched;
	}
	vmax_mv = min(src_vmax_uv / 1000, SAFE_VBUS_MAX_MV);
	tgt_ibat = clamp(target_ibat_ma, 1500, 6000);

	/* CV taper near full battery */
	if (vbat_mv >= SAFE_VBAT_TAPER_MV) {
		if (ibat_ma < 1200) {
			smb_stop_cp(chip, tcpm_psy, "cv_taper_complete", 120);
			goto out_resched;
		}
		new_vbus = max(chip->req_vbus_mv - PPS_STEP_MV, SAFE_VBUS_MIN_MV);
	} else {
		new_vbus = chip->req_vbus_mv;
		if ((chip->last_win_sts & DIV2_WIN_OV) || ibat_ma > tgt_ibat + 150) {
			new_vbus -= PPS_STEP_MV * 2;
		} else if (chip->last_win_sts & DIV2_WIN_UV) {
			new_vbus += PPS_STEP_MV * 2;
		} else if (!(chip->last_ilim_sts & DIV2_IN_ILIM) &&
			   ibat_ma < tgt_ibat - 200) {
			int step = (tgt_ibat - ibat_ma > 1000) ?
				   (PPS_STEP_MV * 4) : PPS_STEP_MV;
			new_vbus += step;
		}
		new_vbus = clamp(new_vbus, SAFE_VBUS_MIN_MV, vmax_mv);
		new_vbus = (new_vbus / PPS_STEP_MV) * PPS_STEP_MV;
	}

	if (new_vbus != chip->req_vbus_mv) {
		rc = psy_set_int(tcpm_psy, POWER_SUPPLY_PROP_VOLTAGE_NOW,
				 new_vbus * 1000);
		if (rc) {
			dev_err(&chip->client->dev, "PPS request %d mV failed: %d\n",
				new_vbus, rc);
			smb_stop_cp(chip, tcpm_psy, "pps_tx_failed", 6);
			goto out_resched;
		}
		chip->req_vbus_mv = new_vbus;
	}

	if (++chip->log_ticks >= 4) {
		int pwr_mw = (vbat_mv * max(ibat_ma, 0)) / 1000;

		chip->log_ticks = 0;
		dev_info(&chip->client->dev,
			 "PPS active: req=%dmV vbus=%dmV vbat=%dmV ibat=%dmA (~%d.%dW) temp=%d.%dC sts=m:%02x/w:%02x/v:%02x/f:%02x/i:%02x\n",
			 chip->req_vbus_mv, vbus_mv, vbat_mv, ibat_ma,
			 pwr_mw / 1000, (pwr_mw % 1000) / 100,
			 temp_dc / 10, abs(temp_dc % 10),
			 chip->last_mode_sts, chip->last_win_sts,
			 chip->last_vin_sts, chip->last_fault_sts,
			 chip->last_ilim_sts);
	}

out_resched:
	if (usb_psy)
		power_supply_put(usb_psy);
	if (bat_psy)
		power_supply_put(bat_psy);
	if (tcpm_psy)
		power_supply_put(tcpm_psy);
	mutex_unlock(&chip->lock);
	mutex_unlock(&enable_lock);

	schedule_delayed_work(&chip->poll_work,
			      msecs_to_jiffies(chip->state == CP_ACTIVE ? 500 : 1000));
}

static enum power_supply_property smb1396_psy_props[] = {
	POWER_SUPPLY_PROP_ONLINE,
	POWER_SUPPLY_PROP_VOLTAGE_NOW,
	POWER_SUPPLY_PROP_CURRENT_MAX,
	POWER_SUPPLY_PROP_STATUS,
};

static int smb1396_psy_get_prop(struct power_supply *psy,
				enum power_supply_property psp,
				union power_supply_propval *val)
{
	struct tb371fc_smb1396 *chip = power_supply_get_drvdata(psy);

	switch (psp) {
	case POWER_SUPPLY_PROP_ONLINE:
		val->intval = chip->switcher_en ? 1 : 0;
		return 0;
	case POWER_SUPPLY_PROP_VOLTAGE_NOW:
		val->intval = chip->req_vbus_mv * 1000;
		return 0;
	case POWER_SUPPLY_PROP_CURRENT_MAX:
		val->intval = chip->req_ibus_ma * 1000;
		return 0;
	case POWER_SUPPLY_PROP_STATUS:
		val->intval = chip->switcher_en ?
			POWER_SUPPLY_STATUS_CHARGING :
			POWER_SUPPLY_STATUS_NOT_CHARGING;
		return 0;
	default:
		return -EINVAL;
	}
}

static const struct power_supply_desc smb1396_psy_desc = {
	.name = "smb1396-cp",
	.type = POWER_SUPPLY_TYPE_USB,
	.properties = smb1396_psy_props,
	.num_properties = ARRAY_SIZE(smb1396_psy_props),
	.get_property = smb1396_psy_get_prop,
};

static int tb371fc_smb1396_probe(struct i2c_client *client)
{
	struct tb371fc_smb1396 *chip;
	struct power_supply_config psy_cfg = {};

	chip = devm_kzalloc(&client->dev, sizeof(*chip), GFP_KERNEL);
	if (!chip)
		return -ENOMEM;

	chip->client = client;
	mutex_init(&chip->lock);
	i2c_set_clientdata(client, chip);
	chip->hw_state = SMB_HW_UNINIT;
	chip->was_disabled = false;

	chip->regmap = devm_regmap_init_i2c(client, &smb1396_regmap_cfg);
	if (IS_ERR(chip->regmap))
		return PTR_ERR(chip->regmap);

	/* The worker owns initialization and retries unconfirmed stops. */
	psy_cfg.drv_data = chip;
	chip->cp_psy = devm_power_supply_register(&client->dev,
						  &smb1396_psy_desc, &psy_cfg);
	if (IS_ERR(chip->cp_psy)) {
		dev_warn(&client->dev, "power_supply register failed: %ld\n",
			 PTR_ERR(chip->cp_psy));
		chip->cp_psy = NULL;
	}

	chip->ws = wakeup_source_register(&client->dev, DRV_NAME);

	INIT_DELAYED_WORK(&chip->poll_work, smb_poll_work);
	schedule_delayed_work(&chip->poll_work, msecs_to_jiffies(1000));

	dev_info(&client->dev,
		 "SMB1396 35W PPS charge-pump driver ready (target_ibat=%dmA max_iin=%dmA)\n",
		 target_ibat_ma, max_iin_ma);
	return 0;
}

static void tb371fc_smb1396_remove(struct i2c_client *client)
{
	struct tb371fc_smb1396 *chip = i2c_get_clientdata(client);
	struct power_supply *tcpm_psy = find_tcpm_psy();
	int attempt, rc = 0;

	cancel_delayed_work_sync(&chip->poll_work);
	/* Match smb_poll_work() lock order: enable_lock -> chip->lock. */
	mutex_lock(&enable_lock);
	mutex_lock(&chip->lock);
	if (chip->hw_state == SMB_HW_READY || chip->state == CP_STOPPING) {
		for (attempt = 0; attempt < 3; attempt++) {
			rc = smb_stop_cp(chip, tcpm_psy, "driver_teardown", 0);
			if (!rc)
				break;
			if (attempt < 2)
				msleep(20);
		}
		if (rc) {
			/* Latch off and fall back to Fixed PD if SMB1396 I2C is lost. */
			enable = false;
			if (chip->hw_state == SMB_HW_READY) {
				int online = -1;
				int pd_rc = smb_confirm_fixed_pd(tcpm_psy, &online);

				dev_crit(&client->dev,
					 "PPS teardown I2C lost (rc=%d): switcher off unconfirmed; fixed PD fallback rc=%d online=%d\n",
					 rc, pd_rc, online);
			} else {
				dev_crit(&client->dev,
					 "PPS stop unconfirmed during teardown: rc=%d (no PPS contract acquired)\n",
					 rc);
			}
		}
	}
	mutex_unlock(&chip->lock);
	mutex_unlock(&enable_lock);
	if (tcpm_psy)
		power_supply_put(tcpm_psy);
	if (chip->ws) {
		wakeup_source_unregister(chip->ws);
		chip->ws = NULL;
	}
}

static void tb371fc_smb1396_shutdown(struct i2c_client *client)
{
	tb371fc_smb1396_remove(client);
}

static const struct of_device_id tb371fc_smb1396_of_match[] = {
	{ .compatible = "lenovo,tb371fc-smb1396-pps" },
	{ .compatible = "qcom,smb1396-div2-cp-master" },
	{ }
};
MODULE_DEVICE_TABLE(of, tb371fc_smb1396_of_match);

static const struct i2c_device_id tb371fc_smb1396_id[] = {
	{ "tb371fc-smb1396-pps", 0 },
	{ }
};
MODULE_DEVICE_TABLE(i2c, tb371fc_smb1396_id);

static struct i2c_driver tb371fc_smb1396_driver = {
	.driver = {
		.name = DRV_NAME,
		.of_match_table = tb371fc_smb1396_of_match,
	},
	.probe = tb371fc_smb1396_probe,
	.remove = tb371fc_smb1396_remove,
	.shutdown = tb371fc_smb1396_shutdown,
	.id_table = tb371fc_smb1396_id,
};

static int __init tb371fc_smb1396_init(void)
{
	struct i2c_adapter *adap;
	struct i2c_board_info info = {};
	int rc;

	rc = i2c_add_driver(&tb371fc_smb1396_driver);
	if (rc)
		return rc;

	/* Auto-attach on i2c-16 @ 0x34 if not instantiated via DT */
	adap = i2c_get_adapter(i2c_bus);
	if (adap) {
		strscpy(info.type, "tb371fc-smb1396-pps", sizeof(info.type));
		info.addr = 0x34;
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

static void __exit tb371fc_smb1396_exit(void)
{
	if (g_auto_client) {
		i2c_unregister_device(g_auto_client);
		g_auto_client = NULL;
	}
	i2c_del_driver(&tb371fc_smb1396_driver);
}

module_init(tb371fc_smb1396_init);
module_exit(tb371fc_smb1396_exit);

MODULE_AUTHOR("TB371FC ACK 6.18 Porting");
MODULE_DESCRIPTION("SMB1396 2:1 Charge Pump + USB PD PPS 35W Fast Charger for TB371FC");
MODULE_LICENSE("GPL");
