
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
typedef uint8_t u8;
#define BIT(n) (1U<<(n))
#define GENMASK(h,l) (((2U<<(h))-1U)&~((1U<<(l))-1U))
#define min(a,b) ((a)<(b)?(a):(b))
#define dev_dbg(dev,...) ((void)dev)
#define dev_info(dev,...) ((void)dev)
#define dev_err(dev,...) ((void)dev)
#define container_of(ptr,type,member) ((type*)((char*)(ptr)-__builtin_offsetof(type,member)))
#define msecs_to_jiffies(n) (n)
struct work_struct { int queued; };
struct delayed_work { struct work_struct work; };
struct tcpc_dev;
struct pmic_typec_port {
  void *regmap, *dev;
  bool sink_enabled, apsd_allowed;
  int vbus_lock;
  bool debouncing_cc; u32 base,requested_icl_ma,apsd_target_ma,apsd_retry;
  struct delayed_work apsd_dwork;
  struct tcpc_dev *apsd_tcpc;
};
struct pmic_typec {struct pmic_typec_port *pmic_typec_port;};
struct tcpc_dev { struct pmic_typec *tcpm; bool fwnode; };
#define tcpc_to_tcpm(c) ((c)->tcpm)
#define fwnode_property_read_bool(f,n) (f)
#define of_machine_is_compatible(s) 1
#define mutex_lock(p) assert(++*(p)==1)
#define mutex_unlock(p) assert(--*(p)==0)
#define mod_delayed_work(q,w,t) ((w)->work.queued=1)
#define cancel_delayed_work(w) ((w)->work.queued=0)
static int fault=-1;
static unsigned int regs[8192], writes;
static int regmap_read(void *m,unsigned int r,unsigned int *v) {
  (void)m; if ((int)r==fault) return -EIO;
  *v=regs[r];return 0;
}
static int regmap_write(void *m,unsigned int r,unsigned int v) {
  (void)m;if ((int)r==fault) return -EIO;
  writes++;regs[r]=v;return 0;
}
static int regmap_update_bits(void *m,unsigned int r,unsigned int mask,unsigned int val) {
  return regmap_write(m,r,(regs[r]&~mask)|(val&mask));
}

#define max(a,b) ((a)>(b)?(a):(b))
#define dev_warn(dev,...) ((void)dev)

#define READ_ONCE(x) (x)
#define TB371FC_SMB5_PERPH_TYPE		0x1004
#define TB371FC_SMB5_CHGR_TYPE		0x02
#define TB371FC_SMB5_AICL_ICL_STATUS	0x1108
#define TB371FC_SMB5_USBIN_CMD_IL	0x1340
#define TB371FC_SMB5_USBIN_SUSPEND_BIT	BIT(0)
#define TB371FC_SMB5_USBIN_ICL_CFG	0x1370
#define TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE	0x1344
#define TB371FC_SMB5_FORCE_9V				BIT(1)
#define TB371FC_SMB5_FORCE_12V				BIT(2)
#define TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG	0x1380
#define TB371FC_SMB5_AICL_EN_BIT		BIT(2)
#define TB371FC_SMB5_AICL_PERIODIC_RERUN_EN_BIT	BIT(4)
#define TB371FC_SMB5_ICL_STEP_MA	50U
#define TB371FC_SMB5_SAFE_ICL_MA	500U
#define TB371FC_SMB5_MAX_ICL_MA		3000U
#define TB371FC_SMB5_PD_MAX_POWER_UW		24000000U
#define TB371FC_SMB5_CMD_ICL_OVERRIDE_REG	0x1342
#define TB371FC_SMB5_ICL_OVERRIDE_BIT		BIT(0)
#define TB371FC_SMB5_USBIN_ICL_OPTIONS_REG	0x1366
#define TB371FC_SMB5_USBIN_MODE_CHG_BIT		BIT(0)
#define TB371FC_SMB5_USB51_MODE_BIT		BIT(1)
#define TB371FC_SMB5_CFG_USB3P0_SEL_BIT		BIT(2)
#define TB371FC_SMB5_USBIN_ICL_OPTIONS_MASK	GENMASK(2, 0)
#define TB371FC_SMB5_USBIN_ICL_OPTIONS_DEFAULT	TB371FC_SMB5_USB51_MODE_BIT
#define TB371FC_SMB5_USBIN_ICL_OPTIONS_HC	TB371FC_SMB5_USBIN_MODE_CHG_BIT
#define TB371FC_SMB5_APSD_STATUS		0x1307
#define TB371FC_SMB5_APSD_RESULT		0x1308
#define TB371FC_SMB5_APSD_RESULT_MASK		GENMASK(6, 0)
#define TB371FC_SMB5_APSD_QC_3P0_BIT		BIT(6)
#define TB371FC_SMB5_APSD_QC_2P0_BIT		BIT(5)
#define TB371FC_SMB5_APSD_FLOAT_BIT		BIT(4)
#define TB371FC_SMB5_APSD_DCP_BIT		BIT(3)
#define TB371FC_SMB5_APSD_CDP_BIT		BIT(2)
#define TB371FC_SMB5_APSD_OCP_BIT		BIT(1)
#define TB371FC_SMB5_APSD_SDP_BIT		BIT(0)
#define TB371FC_SMB5_APSD_DONE_BIT		BIT(0)
#define TB371FC_SMB5_CDP_ICL_MA			1500U
#define TB371FC_SMB5_DCP_ICL_MA			1500U
#define TB371FC_SMB5_APSD_WORK_DELAY_MS		1000U
#define TB371FC_SMB5_APSD_MAX_RETRY		4U
#define TYPEC_SNK_STATUS_REG				0x06
#define DETECTED_SNK_TYPE_MASK				GENMASK(6, 0)
#define SNK_RP_STD					BIT(3)
#define TYPEC_MISC_STATUS_REG				0x0B
#define TYPEC_WATER_DETECTION_STATUS			BIT(7)
#define SNK_SRC_MODE					BIT(6)
#define TYPEC_VBUS_DETECT				BIT(5)
#define TYPEC_VBUS_ERROR_STATUS				BIT(4)
#define CC_ATTACHED					BIT(0)
static int tb371fc_smb5_verify(struct pmic_typec_port *port)
{
	unsigned int kind;
	int ret;

	ret = regmap_read(port->regmap, TB371FC_SMB5_PERPH_TYPE, &kind);
	if (ret)
		return ret;
	return kind == TB371FC_SMB5_CHGR_TYPE ? 0 : -ENODEV;
}

/*
 * A zero request at 5 V is ambiguous. Start at the safe limit until
 * the worker confirms both default Rp and a valid BC1.2 result.
 * A nonzero request, including transition standby, is a ceiling.
 */
static u32 tb371fc_icl_ma(u32 ma, u32 mv, u32 legacy_ma, bool fixed_5v)
{
	u32 cap = fixed_5v ? TB371FC_SMB5_SAFE_ICL_MA : TB371FC_SMB5_MAX_ICL_MA;

	if (mv > 5000)
		cap = min(cap, TB371FC_SMB5_PD_MAX_POWER_UW / mv);
	if (mv == 5000 && !ma)
		ma = legacy_ma ? legacy_ma : TB371FC_SMB5_SAFE_ICL_MA;

	return min(ma, cap);
}

static int tb371fc_smb5_set_icl_ma(struct pmic_typec_port *port, u32 target_ma)
{
	u8 code = target_ma / TB371FC_SMB5_ICL_STEP_MA;
	unsigned int cfg_rb, aicl_rb;
	int ret;

	ret = regmap_write(port->regmap, TB371FC_SMB5_USBIN_ICL_CFG, code);
	if (ret)
		return ret;

	ret = regmap_read(port->regmap, TB371FC_SMB5_USBIN_ICL_CFG, &cfg_rb);
	if (ret)
		return ret;
	if ((u8)cfg_rb != code)
		return -EIO;

	ret = regmap_read(port->regmap, TB371FC_SMB5_AICL_ICL_STATUS, &aicl_rb);
	if (ret)
		return ret;
	dev_dbg(port->dev, "smb5 target=%umA cfg=%umA aicl=%umA\n",
		target_ma, cfg_rb * TB371FC_SMB5_ICL_STEP_MA,
		aicl_rb * TB371FC_SMB5_ICL_STEP_MA);
	return 0;
}

/* Only a positive, unambiguous BC1.2 result qualifies for more current. */
static u32 tb371fc_smb5_apsd_icl_ma(u32 result)
{
	switch (result & TB371FC_SMB5_APSD_RESULT_MASK) {
	case TB371FC_SMB5_APSD_CDP_BIT:
		return TB371FC_SMB5_CDP_ICL_MA;
	case TB371FC_SMB5_APSD_DCP_BIT:
	case TB371FC_SMB5_APSD_DCP_BIT | TB371FC_SMB5_APSD_QC_2P0_BIT:
	case TB371FC_SMB5_APSD_DCP_BIT | TB371FC_SMB5_APSD_QC_3P0_BIT:
		return TB371FC_SMB5_DCP_ICL_MA;
	default:
		return TB371FC_SMB5_SAFE_ICL_MA;
	}
}

/* TCPM's zero current does not distinguish default Rp from an open CC. */
static int tb371fc_smb5_default_rp(struct pmic_typec_port *port)
{
	unsigned int misc, snk;
	int ret;

	if (READ_ONCE(port->debouncing_cc))
		return 0;

	ret = regmap_read(port->regmap, port->base + TYPEC_MISC_STATUS_REG, &misc);
	if (ret)
		return ret;
	if ((misc & (CC_ATTACHED | SNK_SRC_MODE | TYPEC_VBUS_DETECT |
		     TYPEC_VBUS_ERROR_STATUS | TYPEC_WATER_DETECTION_STATUS)) !=
	    (CC_ATTACHED | TYPEC_VBUS_DETECT))
		return 0;

	ret = regmap_read(port->regmap, port->base + TYPEC_SNK_STATUS_REG, &snk);
	if (ret)
		return ret;

	return (snk & DETECTED_SNK_TYPE_MASK) == SNK_RP_STD;
}

static void tb371fc_smb5_apsd_work(struct work_struct *work)
{
	struct pmic_typec_port *port =
		container_of(work, struct pmic_typec_port, apsd_dwork.work);
	struct tcpc_dev *tcpc;
	unsigned int status = 0, result = 0;
	u32 target_ma;
	bool fixed_5v;
	int ret;

	mutex_lock(&port->vbus_lock);
	if (!port->sink_enabled || !port->apsd_allowed)
		goto out;

	tcpc = port->apsd_tcpc;
	ret = tb371fc_smb5_verify(port);
	if (ret)
		goto failed;
	ret = regmap_read(port->regmap, TB371FC_SMB5_APSD_STATUS, &status);
	if (ret)
		goto failed;
	if (!(status & TB371FC_SMB5_APSD_DONE_BIT)) {
		if (port->apsd_retry < TB371FC_SMB5_APSD_MAX_RETRY) {
			port->apsd_retry++;
			mod_delayed_work(system_wq, &port->apsd_dwork,
					 msecs_to_jiffies(TB371FC_SMB5_APSD_WORK_DELAY_MS));
		} else {
			dev_info(port->dev, "tb371fc smb5 APSD not done status=0x%02x\n",
				 status);
		}
		goto out;
	}

	ret = regmap_read(port->regmap, TB371FC_SMB5_APSD_RESULT, &result);
	if (ret)
		goto failed;

	fixed_5v = fwnode_property_read_bool(tcpc->fwnode,
					     "lenovo,fixed-5v-test-only");
	target_ma = tb371fc_icl_ma(0, 5000, tb371fc_smb5_apsd_icl_ma(result),
				  fixed_5v);
	if (target_ma > TB371FC_SMB5_SAFE_ICL_MA) {
		ret = tb371fc_smb5_default_rp(port);
		if (ret < 0)
			goto failed;
		if (!ret)
			goto out;
	}
	ret = tb371fc_smb5_set_icl_ma(port, target_ma);
	if (ret)
		goto failed;
	dev_info(port->dev, "smb5 APSD result=0x%02x target=%umA\n",
		 result, target_ma);
	goto out;
failed:
	dev_err(port->dev, "smb5 APSD/ICL update failed: %d\n", ret);
out:
	mutex_unlock(&port->vbus_lock);
}

static int tb371fc_smb5_set_aicl(struct pmic_typec_port *port, bool enable)
{
	unsigned int bits = TB371FC_SMB5_AICL_EN_BIT |
			    TB371FC_SMB5_AICL_PERIODIC_RERUN_EN_BIT;

	return regmap_update_bits(port->regmap, TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG,
				  bits, enable ? bits : 0);
}

static int tb371fc_smb5_restore_usb51(struct pmic_typec_port *port)
{
	int ret;

	ret = regmap_update_bits(port->regmap, TB371FC_SMB5_CMD_ICL_OVERRIDE_REG,
				 TB371FC_SMB5_ICL_OVERRIDE_BIT, 0);
	if (ret)
		return ret;

	return regmap_update_bits(port->regmap, TB371FC_SMB5_USBIN_ICL_OPTIONS_REG,
				  TB371FC_SMB5_USBIN_ICL_OPTIONS_MASK,
				  TB371FC_SMB5_USBIN_ICL_OPTIONS_DEFAULT);
}

static int tb371fc_smb5_exit_fixed_hv(struct pmic_typec_port *port)
{
	unsigned int mode;
	int ret;

	/*
	 * A 5 V callback can also be standby before a voltage increase.
	 * Only undo an existing FORCE_9V or FORCE_12V selection. Leave
	 * CONTINUOUS alone: the PHY may have prepared a new Request.
	 */
	ret = regmap_read(port->regmap, TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE,
			  &mode);
	if (ret)
		return ret;
	if (mode != TB371FC_SMB5_FORCE_9V && mode != TB371FC_SMB5_FORCE_12V)
		return 0;

	ret = tb371fc_smb5_set_aicl(port, true);
	if (ret)
		return ret;

	/* A concurrent Source_Cap write must keep its CONTINUOUS bit. */
	return regmap_update_bits(port->regmap, TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE,
				  TB371FC_SMB5_FORCE_9V | TB371FC_SMB5_FORCE_12V, 0);
}

static int tb371fc_smb5_set_sink(struct pmic_typec_port *port,
				 struct tcpc_dev *tcpc, bool sink)
{
	unsigned int val = sink ? 0 : TB371FC_SMB5_USBIN_SUSPEND_BIT;
	unsigned int rb = 0;
	int ret;

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return 0;

	/* Revoke pending APSD even if the first register read fails. */
	if (!sink) {
		port->sink_enabled = false;
		cancel_delayed_work(&port->apsd_dwork);
		port->apsd_tcpc = NULL;
		port->apsd_allowed = false;
	}

	ret = tb371fc_smb5_verify(port);
	if (ret)
		return ret;

	if (!sink) {
		ret = regmap_write(port->regmap,
				   TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE, 0);
		if (ret)
			return ret;
		ret = tb371fc_smb5_set_aicl(port, true);
		if (ret)
			return ret;
		ret = tb371fc_smb5_set_icl_ma(port, TB371FC_SMB5_SAFE_ICL_MA);
		if (ret)
			return ret;
		ret = tb371fc_smb5_restore_usb51(port);
		if (ret)
			return ret;
	}

	ret = regmap_update_bits(port->regmap, TB371FC_SMB5_USBIN_CMD_IL,
				 TB371FC_SMB5_USBIN_SUSPEND_BIT, val);
	if (ret)
		return ret;
	ret = regmap_read(port->regmap, TB371FC_SMB5_USBIN_CMD_IL, &rb);
	if (ret)
		return ret;
	if ((rb & TB371FC_SMB5_USBIN_SUSPEND_BIT) != val)
		return -EIO;
	if (sink) {
		port->sink_enabled = true;
		port->apsd_tcpc = tcpc;
		if (port->apsd_allowed)
			mod_delayed_work(system_wq, &port->apsd_dwork,
					 msecs_to_jiffies(TB371FC_SMB5_APSD_WORK_DELAY_MS));
	}
	return 0;
}

static int tb371fc_smb5_set_adapter_allowance(struct pmic_typec_port *port,
						       u32 mv)
{
	u8 val;
	int ret;

	if (mv == 9000)
		val = TB371FC_SMB5_FORCE_9V;
	else if (mv == 12000)
		val = TB371FC_SMB5_FORCE_12V;
	else if (mv > 5000)
		val = BIT(3); /* CONTINUOUS for PPS and intermediate PD voltages */
	else
		return 0;

	ret = regmap_write(port->regmap,
			   TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE, val);
	if (ret)
		return ret;

	/* AICL may otherwise raise the input limit above the PD contract. */
	return tb371fc_smb5_set_aicl(port, false);
}

static int qcom_pmic_typec_port_set_current_limit(struct tcpc_dev *tcpc,
						  u32 max_ma, u32 mv)
{
	struct pmic_typec *tcpm = tcpc_to_tcpm(tcpc);
	struct pmic_typec_port *port = tcpm->pmic_typec_port;
	bool legacy = !max_ma && mv == 5000;
	bool fixed_5v;
	u32 limit_ma;
	int ret;

	mutex_lock(&port->vbus_lock);
	/* Never reuse a classification from an earlier request or attachment. */
	port->apsd_allowed = false;
	cancel_delayed_work(&port->apsd_dwork);
	ret = tb371fc_smb5_verify(port);
	if (ret)
		goto out;
	fixed_5v = fwnode_property_read_bool(tcpc->fwnode,
					     "lenovo,fixed-5v-test-only");
	limit_ma = tb371fc_icl_ma(max_ma, mv, 0, fixed_5v);
	ret = tb371fc_smb5_set_adapter_allowance(port, mv);
	if (ret)
		goto out;
	ret = tb371fc_smb5_set_icl_ma(port, limit_ma);
	if (!ret && mv > 5000) {
		/*
		 * SMB5 powers up in USB51 mode (0x02) with ICL override off.
		 * Switch to the high-current charging input mode and enable
		 * ICL override only after the requested ICL has been written;
		 * otherwise the input current limit is not enforced and a PD
		 * source can trip at high voltage.
		 */
		ret = regmap_update_bits(port->regmap,
					 TB371FC_SMB5_USBIN_ICL_OPTIONS_REG,
					 TB371FC_SMB5_USBIN_ICL_OPTIONS_MASK,
					 TB371FC_SMB5_USBIN_ICL_OPTIONS_HC);
		if (!ret)
			ret = regmap_update_bits(port->regmap,
						 TB371FC_SMB5_CMD_ICL_OVERRIDE_REG,
						 TB371FC_SMB5_ICL_OVERRIDE_BIT,
						 TB371FC_SMB5_ICL_OVERRIDE_BIT);
	} else if (!ret) {
		ret = tb371fc_smb5_restore_usb51(port);
		if (!ret && port->sink_enabled && mv == 5000 && max_ma)
			ret = tb371fc_smb5_exit_fixed_hv(port);
	}
	if (!ret && legacy) {
		port->apsd_allowed = true;
		port->apsd_retry = 0;
		if (port->sink_enabled)
			mod_delayed_work(system_wq, &port->apsd_dwork,
					 msecs_to_jiffies(TB371FC_SMB5_APSD_WORK_DELAY_MS));
	}
out:
	mutex_unlock(&port->vbus_lock);
	return ret;
}


#define ICL (regs[TB371FC_SMB5_USBIN_ICL_CFG]*TB371FC_SMB5_ICL_STEP_MA)
#define set(ma,mv) qcom_pmic_typec_port_set_current_limit(&tc,ma,mv)
#define allow regs[TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE]
#define mask (TB371FC_SMB5_AICL_EN_BIT|TB371FC_SMB5_AICL_PERIODIC_RERUN_EN_BIT)
#define aicl (regs[TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG]&mask)
#define over (regs[TB371FC_SMB5_CMD_ICL_OVERRIDE_REG]&TB371FC_SMB5_ICL_OVERRIDE_BIT)
#define log(s) printf("%s allow=%x AICL=%x override=%x ICL=%u\n",s,allow,aicl,over,ICL)
int main(void){
 struct pmic_typec_port p={0}; struct pmic_typec pm={&p}; struct tcpc_dev tc={&pm,false};
 regs[TB371FC_SMB5_PERPH_TYPE]=TB371FC_SMB5_CHGR_TYPE;
 assert(!tb371fc_smb5_set_sink(&p,&tc,false));
 assert(!set(500,5000));log("5V");
 assert(!tb371fc_smb5_set_sink(&p,&tc,true));
 allow=BIT(3); /* Model prior successful PHY write, not reception */
 assert(!set(500,5000));log("SourceCap(sim)->5V");
 for(unsigned mv=9000;mv<=12000;mv+=3000){
  assert(!set(3000,mv));log(mv==9000?"9V":"12V");
  assert(ICL*mv<=24000000 && over && !aicl);
  assert(!set(250,mv));assert(ICL==250);
  assert(!set(500,5000));log("direct->5V");assert(!over && ICL==500);
  assert(!set(2000,mv));
  assert(!tb371fc_smb5_set_sink(&p,&tc,false));log("sink-off");
  assert(aicl==mask&&!over&&!allow);
  assert(!set(500,5000)&&!tb371fc_smb5_set_sink(&p,&tc,true));
  log("sink-on 5V");
 }
 fault=TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE;
 int rc=set(2000,12000);printf("allow fault rc=%d\n",rc);log("fault");
 return 0;
}
