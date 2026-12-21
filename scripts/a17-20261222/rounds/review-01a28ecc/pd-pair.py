"""Run python pd.py /path/to/round1, compile and run board.c and candidate.c."""
from pathlib import Path
import sys
r=Path(sys.argv[1])
prefix=(r/'power-test.py').read_text().split("body = r'''")[1].split("'''")[0]
prefix=prefix.replace('u32 apsd_target_ma','u32 requested_icl_ma,apsd_target_ma')+'''
#define max(a,b) ((a)>(b)?(a):(b))
#define dev_warn(dev,...) ((void)dev)
'''
tests=r'''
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
'''
for name,src in [('board',r/'board/drivers/usb/typec/tcpm/qcom'),('joined',Path(sys.argv[2])/'drivers/usb/typec/tcpm/qcom')]:
 s=(src/'qcom_pmic_typec_port.c').read_text()
 defines='\n'.join(l for l in s.splitlines() if l.startswith('#define TB371FC_SMB5_')) + '\n' + '\n'.join(l for l in s.splitlines() if l.startswith('#define ') and len(l.split())>1 and l.split()[1] in ('TYPEC_MISC_STATUS_REG','TYPEC_SNK_STATUS_REG','CC_ATTACHED','SNK_SRC_MODE','TYPEC_VBUS_DETECT','TYPEC_VBUS_ERROR_STATUS','TYPEC_WATER_DETECTION_STATUS','DETECTED_SNK_TYPE_MASK','SNK_RP_STD'))
 a=s.index('static ',s.index('TB371FC_SMB5_APSD_MAX_RETRY'))
 b=s.index('static int qcom_pmic_typec_port_set_vbus(',a)
 prefix2=prefix.replace('u32 requested_icl_ma','bool debouncing_cc; u32 base,requested_icl_ma')+'\n#define READ_ONCE(x) (x)\n'
 Path(name+'.c').write_text(prefix2+defines+'\n'+s[a:b]+tests)

