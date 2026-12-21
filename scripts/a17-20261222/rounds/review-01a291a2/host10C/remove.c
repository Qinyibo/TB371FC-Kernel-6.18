
#include <stdio.h>
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#define BIT(n) (1U<<(n))
typedef unsigned char u8;
#define dev_err_ratelimited(...) ((void)0)
#define dev_warn_ratelimited(...) ((void)0)
#define dev_info(...) ((void)0)
#define POWER_SUPPLY_PROP_ONLINE 0
#define power_supply_changed(x) ((void)0)
#define power_supply_get_by_name(x) NULL
#define __pm_relax(x) (--held)
#define __pm_stay_awake(x) (++held)
enum { CP_IDLE,CP_STARTING,CP_ACTIVE,CP_STOPPING,CP_COOLDOWN };
enum { SMB_HW_UNINIT, SMB_HW_INIT_FAILED, SMB_HW_READY };
struct tb371fc_smb1396 {void *ws;int state,hw_state,req_vbus_mv,req_ibus_ma,vbus_low_ticks,cooldown_ticks,cp_psy;bool switcher_en,pps_unsupported,ws_held,was_disabled;const char *stop_reason;};
struct power_supply {int online;};
static int fault,writes,held,requests,inits;
static bool enable;
#define SMB1396_MISC_SL_SWITCH_EN_REG	0x2631
#define   EN_SWITCHER			BIT(0)
#define SMB1396_MODE_STATUS_REG		0x2641
#define   PRE_EN_DCDC			BIT(6)
#define TCPM_PSY_OFFLINE		0
#define TCPM_PSY_FIXED_ONLINE		1
#define TCPM_PSY_PPS_ONLINE		2
static int smb_update(void *p,int r,int m,int v){assert(!v);writes++;return fault==1?-EIO:0;}
static int smb_read(void *p,int r,u8 *v){
 bool mode=r==SMB1396_MODE_STATUS_REG;
 if(fault==(mode?3:2))return -EIO;
 *v=mode?(fault==5?PRE_EN_DCDC:0):(fault==4?EN_SWITCHER:0);return 0;
}
static int psy_get_int(struct power_supply *p,int prop,int *x){if(fault==6)return -EIO;*x=p->online;return 0;}
static int psy_set_int(struct power_supply *p,int prop,int x){requests++;if(fault==7)return -EIO;if(fault!=8)p->online=x;return 0;}
static int id_rc;
static int smb_identify(void *p){return id_rc;}
static int smb_hw_init_locked(void *p){inits++;return -EIO;}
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

static void gate(struct tb371fc_smb1396 *chip,struct power_supply *tcpm_psy){int rc,tcpm_online;void *bat_psy,*usb_psy;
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

	out_resched: return;}

#define SAFE_TEMP_MIN_DECI_C		120	/* 12.0 C */
#define SAFE_TEMP_MAX_DECI_C		435	/* 43.5 C */
#define SAFE_TEMP_CUTOFF_DECI_C		450	/* 45.0 C */
static void thermal(struct tb371fc_smb1396 *chip,struct power_supply *tcpm_psy,int temp_dc){
if (temp_dc >= SAFE_TEMP_CUTOFF_DECI_C || temp_dc < SAFE_TEMP_MIN_DECI_C) {
		smb_stop_cp(chip, tcpm_psy, "temp_out_of_range", 40);
		goto out_resched;
	}
	out_resched: return;}
static int gate_before_configuration(struct tb371fc_smb1396 *chip)
{
	u8 mode;
	int rc;

	/* Ensure switcher is OFF before configuration */
	rc = smb_confirm_switcher_off(chip, &mode);
	if (rc)
		return rc;

 return 42;
}

static struct power_supply contract={2};
static int cancelled,locked,unregistered,errors,refs;
struct i2c_client {struct tb371fc_smb1396 *drvdata;};
#define i2c_get_clientdata(x) (x)->drvdata
#define find_tcpm_psy() (refs++,&contract)
#define power_supply_put(x) (--refs)
#define mutex_lock(x) do{assert(cancelled&&!locked);locked++;}while(0)
#define mutex_unlock(x) do{assert(locked==1);locked--;}while(0)
#define cancel_delayed_work_sync(x) do{assert(!locked);cancelled++;}while(0)
#define wakeup_source_unregister(x) do{unregistered++;}while(0)
#define msleep(x) assert(x==20)
#define dev_err(...) (++errors)
static void tb371fc_smb1396_remove(struct i2c_client *client)
{
	struct tb371fc_smb1396 *chip = i2c_get_clientdata(client);
	struct power_supply *tcpm_psy = find_tcpm_psy();
	int attempt, rc = 0;

	cancel_delayed_work_sync(&chip->poll_work);
	mutex_lock(&chip->lock);
	if (chip->hw_state == SMB_HW_READY || chip->state == CP_STOPPING) {
		for (attempt = 0; attempt < 3; attempt++) {
			rc = smb_stop_cp(chip, tcpm_psy, "driver_teardown", 0);
			if (!rc)
				break;
			if (attempt < 2)
				msleep(20);
		}
		if (rc)
			dev_err(&client->dev, "PPS stop unconfirmed during teardown: %d\n", rc);
	}
	mutex_unlock(&chip->lock);
	if (tcpm_psy)
		power_supply_put(tcpm_psy);
	if (chip->ws) {
		wakeup_source_unregister(chip->ws);
		chip->ws = NULL;
	}
}


int main(void) {
 struct tb371fc_smb1396 p={0};
 struct i2c_client cl={&p};
 for(fault=1; fault<=5; fault++) {
   p.switcher_en=true;assert(gate_before_configuration(&p)<0&&p.switcher_en);
 }
 fault=0;assert(gate_before_configuration(&p)==42&&!p.switcher_en);
 puts("PASS switch write/control/mode faults block configuration, readback required");
 p.hw_state=SMB_HW_INIT_FAILED;p.state=CP_IDLE;
 int start=writes;tb371fc_smb1396_remove(&cl);
 assert(writes==start&&!locked&&!refs&&!errors);
 p.state=CP_STOPPING;p.stop_reason="init_failed";p.ws=&p;p.ws_held=1;held=1;
 cancelled=0;tb371fc_smb1396_remove(&cl);
 assert(!held&&!errors&&!refs&&unregistered==1&&writes==start+1&&requests==0);
 puts("PASS FAILED idle remove no writes, STOPPING remove confirms off without changing TCPM");
 p.state=CP_STOPPING;p.ws=&p;p.ws_held=1;held=1;fault=1;cancelled=0;
 tb371fc_smb1396_remove(&cl);
 assert(!refs&&!locked&&errors==1&&unregistered==2&&writes==start+4&&p.state==CP_STOPPING);
 puts("LIMIT permanent bus loss: 3 writes, error reported, source unregistered, shutdown unconfirmed");
}
