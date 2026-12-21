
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
#define TB371FC_SMB5_DCP_ICL_MA			1600U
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
static bool tb371fc_smb5_verify(struct pmic_typec_port *port)
{
	unsigned int kind = 0;

	if (!of_machine_is_compatible("lenovo,tb371fc"))
		return false;
	if (regmap_read(port->regmap, TB371FC_SMB5_PERPH_TYPE, &kind))
		return false;
	return kind == TB371FC_SMB5_CHGR_TYPE;
}

static int tb371fc_smb5_set_icl_ma(struct pmic_typec_port *port,
				   struct tcpc_dev *tcpc, u32 req_ma)
{
	bool fixed_5v_only = fwnode_property_read_bool(tcpc->fwnode,
						       "lenovo,fixed-5v-test-only");
	u32 cap_ma = fixed_5v_only ? TB371FC_SMB5_SAFE_ICL_MA : TB371FC_SMB5_MAX_ICL_MA;
	/* TCPM passes 0 mA for TYPEC_CC_RP_DEF (non-PD default 500mA); true sink-off uses 0x1340 bit 0. */
	u32 eff_ma = req_ma;

	if (port->sink_enabled && port->apsd_target_ma &&
	    req_ma <= TB371FC_SMB5_SAFE_ICL_MA)
		eff_ma = max(eff_ma, port->apsd_target_ma);
	eff_ma = eff_ma ? eff_ma : TB371FC_SMB5_SAFE_ICL_MA;
	u32 target_ma = min(eff_ma, cap_ma);
	u8 code = target_ma / TB371FC_SMB5_ICL_STEP_MA;
	unsigned int cfg_rb = 0, aicl_rb = 0;
	int ret;

	if (!tb371fc_smb5_verify(port))
		return -ENODEV;

	ret = regmap_write(port->regmap, TB371FC_SMB5_USBIN_ICL_CFG, code);
	if (ret)
		return ret;

	ret = regmap_read(port->regmap, TB371FC_SMB5_USBIN_ICL_CFG, &cfg_rb);
	if (ret)
		return ret;
	if ((u8)cfg_rb != code)
		return -EIO;

	regmap_read(port->regmap, TB371FC_SMB5_AICL_ICL_STATUS, &aicl_rb);
	dev_info(port->dev, "tb371fc smb5 icl req=%umA target=%umA cfg=%umA aicl=%umA\n",
		req_ma, target_ma, (u32)cfg_rb * TB371FC_SMB5_ICL_STEP_MA,
		(u32)aicl_rb * TB371FC_SMB5_ICL_STEP_MA);
	return 0;
}

/*
 * Match the stock SMB5 APSD current selection: FLOAT, OCP, DCP and
 * QC-classified sources use the DCP current, CDP uses CDP current.
 */
static u32 tb371fc_smb5_apsd_icl_ma(u32 result, bool *known)
{
	u32 type = result & TB371FC_SMB5_APSD_RESULT_MASK;

	*known = true;
	if (type & (TB371FC_SMB5_APSD_QC_3P0_BIT |
		    TB371FC_SMB5_APSD_QC_2P0_BIT |
		    TB371FC_SMB5_APSD_DCP_BIT |
		    TB371FC_SMB5_APSD_FLOAT_BIT |
		    TB371FC_SMB5_APSD_OCP_BIT))
		return TB371FC_SMB5_DCP_ICL_MA;
	if (type & TB371FC_SMB5_APSD_CDP_BIT)
		return TB371FC_SMB5_CDP_ICL_MA;
	if (type & TB371FC_SMB5_APSD_SDP_BIT)
		return TB371FC_SMB5_SAFE_ICL_MA;
	*known = false;
	return 0;
}

static void tb371fc_smb5_apsd_work(struct work_struct *work)
{
	struct pmic_typec_port *port =
		container_of(work, struct pmic_typec_port, apsd_dwork.work);
	struct tcpc_dev *tcpc;
	unsigned int status = 0, result = 0;
	u32 target_ma;
	bool known;
	int ret;

	mutex_lock(&port->vbus_lock);
	if (!port->sink_enabled || !tb371fc_smb5_verify(port))
		goto out;

	tcpc = port->apsd_tcpc;
	ret = regmap_read(port->regmap, TB371FC_SMB5_APSD_STATUS, &status);
	if (ret)
		goto out;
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
		goto out;

	target_ma = tb371fc_smb5_apsd_icl_ma(result, &known);
	if (!known) {
		dev_info(port->dev, "tb371fc smb5 APSD unknown result=0x%02x\n",
			 result);
		goto out;
	}
	port->apsd_target_ma = target_ma;
	dev_info(port->dev, "tb371fc smb5 APSD result=0x%02x floor=%umA\n",
		 result, target_ma);
	tb371fc_smb5_set_icl_ma(port, tcpc, port->requested_icl_ma);
out:
	mutex_unlock(&port->vbus_lock);
}

static int tb371fc_smb5_set_sink(struct pmic_typec_port *port,
				 struct tcpc_dev *tcpc, bool sink)
{
	unsigned int val = sink ? 0 : TB371FC_SMB5_USBIN_SUSPEND_BIT;
	unsigned int rb = 0;
	int ret;

	if (!tb371fc_smb5_verify(port))
		return 0;

	if (!sink) {
		port->sink_enabled = false;
		cancel_delayed_work(&port->apsd_dwork);
		port->apsd_tcpc = NULL;
		port->apsd_target_ma = 0;
		port->requested_icl_ma = 0;
		ret = regmap_write(port->regmap,
				   TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE, 0);
		if (ret)
			return ret;
		ret = regmap_update_bits(port->regmap,
					 TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG,
					 TB371FC_SMB5_AICL_EN_BIT |
					 TB371FC_SMB5_AICL_PERIODIC_RERUN_EN_BIT,
					 TB371FC_SMB5_AICL_EN_BIT |
					 TB371FC_SMB5_AICL_PERIODIC_RERUN_EN_BIT);
		if (ret)
			return ret;
		tb371fc_smb5_set_icl_ma(port, tcpc, TB371FC_SMB5_SAFE_ICL_MA);
		ret = regmap_update_bits(port->regmap,
					 TB371FC_SMB5_CMD_ICL_OVERRIDE_REG,
					 TB371FC_SMB5_ICL_OVERRIDE_BIT, 0);
		if (ret)
			return ret;
		ret = regmap_update_bits(port->regmap,
					 TB371FC_SMB5_USBIN_ICL_OPTIONS_REG,
					 TB371FC_SMB5_USBIN_ICL_OPTIONS_MASK,
					 TB371FC_SMB5_USBIN_ICL_OPTIONS_DEFAULT);
		if (ret)
			return ret;
	} else {
		port->sink_enabled = true;
		port->apsd_tcpc = tcpc;
		port->apsd_target_ma = 0;
		port->apsd_retry = 0;
		mod_delayed_work(system_wq, &port->apsd_dwork,
				 msecs_to_jiffies(TB371FC_SMB5_APSD_WORK_DELAY_MS));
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
	return 0;
}

static void tb371fc_smb5_set_adapter_allowance(struct pmic_typec_port *port,
						       u32 mv)
{
	u8 val;
	int ret;

	if (!tb371fc_smb5_verify(port))
		return;

	if (mv == 9000)
		val = BIT(1);
	else if (mv == 12000)
		val = BIT(2);
	else if (mv > 5000)
		val = BIT(3); /* CONTINUOUS for PPS and intermediate PD voltages */
	else
		return;

	ret = regmap_write(port->regmap,
			   TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE, val);
	if (ret)
		dev_warn(port->dev, "tb371fc smb5 allowance %umV write failed: %d\n",
			 mv, ret);

	/* AICL may otherwise raise the input limit above the PD contract. */
	ret = regmap_update_bits(port->regmap,
				 TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG,
				 TB371FC_SMB5_AICL_EN_BIT |
				 TB371FC_SMB5_AICL_PERIODIC_RERUN_EN_BIT, 0);
	if (ret)
		dev_warn(port->dev, "tb371fc smb5 AICL disable failed: %d\n", ret);
}

static int qcom_pmic_typec_port_set_current_limit(struct tcpc_dev *tcpc,
						  u32 max_ma, u32 mv)
{
	struct pmic_typec *tcpm = tcpc_to_tcpm(tcpc);
	struct pmic_typec_port *port = tcpm->pmic_typec_port;
	u32 limit_ma = max_ma;
	int ret;

	/*
	 * Keep high-voltage PD input within the source's advertised PDO and
	 * cap it at 24W (2A at 12V). The SMB5 boot input mode does not honor
	 * the software ICL reliably at high voltage, so the mode/override
	 * programming below makes this limit effective.
	 */
	if (mv > 5000)
		limit_ma = min(limit_ma, TB371FC_SMB5_PD_MAX_POWER_UW / mv);

	mutex_lock(&port->vbus_lock);
	port->requested_icl_ma = limit_ma;
	tb371fc_smb5_set_adapter_allowance(port, mv);
	ret = tb371fc_smb5_set_icl_ma(port, tcpc, limit_ma);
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
		/* Drop ICL override and restore the power-on USB51 mode. */
		ret = regmap_update_bits(port->regmap,
					 TB371FC_SMB5_CMD_ICL_OVERRIDE_REG,
					 TB371FC_SMB5_ICL_OVERRIDE_BIT, 0);
		if (!ret)
			ret = regmap_update_bits(port->regmap,
						 TB371FC_SMB5_USBIN_ICL_OPTIONS_REG,
						 TB371FC_SMB5_USBIN_ICL_OPTIONS_MASK,
						 TB371FC_SMB5_USBIN_ICL_OPTIONS_DEFAULT);
	}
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
