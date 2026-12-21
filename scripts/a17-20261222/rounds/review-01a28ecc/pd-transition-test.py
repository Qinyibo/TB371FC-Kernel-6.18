"""python3 pd-transition-test.py board/tcpm.c patched/tcpm.c joined.c
Use pd-pair.py on the post-0013 tree to generate joined.c. Host only."""
from pathlib import Path
import sys
board=Path(sys.argv[3]).read_text(encoding='utf8').split('int main(void)')[0]
board=board.replace('struct tcpc_dev { struct pmic_typec *tcpm; bool fwnode; };',
'''struct tcpc_dev { struct pmic_typec *tcpm; bool fwnode;
 int (*set_current_limit)(struct tcpc_dev *,u32,u32); };''')
common=r'''
#undef log
#ifndef EOPNOTSUPP
#define EOPNOTSUPP 95
#endif
enum {SNK_TRANSITION_SINK, SNK_TRANSITION_SINK_VBUS, SNK_READY, ERROR_RECOVERY, TYPEC_PWR_MODE_PD};
struct tcpm_port {
 struct tcpc_dev *tcpc;
 bool vbus_present, explicit_contract, aug_supply_req_pending;
 u32 current_limit,supply_voltage,req_current_limit,req_supply_voltage;
 int state,aug_supply_req_status,aug_supply_req_complete;
 struct {bool active;} pps_data;
};
static unsigned int notices,thresholds;
static int threshold_fault;
#define tcpm_log(...) ((void)0)
#define tcpm_log_force(...) ((void)0)
#define power_supply_changed(x) ((void)++notices)
#define complete(ptr) ((void)++*(ptr))
#define tcpm_set_state(p,s,d) ((p)->state=(s))
static int tcpm_set_auto_vbus_discharge_threshold(struct tcpm_port*p,int mode,bool pps,u32 mv){
 assert(p->supply_voltage==mv && mode==TYPEC_PWR_MODE_PD && pps==p->pps_data.active);
 thresholds++;
 return threshold_fault;
}
'''
cases=r'''
static void apply(struct tcpm_port *p,bool delayed){
 p->state=SNK_TRANSITION_SINK;p->vbus_present=!delayed;
 unsigned int n=notices;
 unsigned int prior=writes;
 ps_rdy(p);
 if(delayed){
  assert(p->state==SNK_TRANSITION_SINK_VBUS && n==notices && prior==writes);
  p->vbus_present=true;
  vbus_on(p);
 }
}
int main(void){
 struct pmic_typec_port p={0};struct pmic_typec pm={&p};
 struct tcpc_dev tc={&pm,false,qcom_pmic_typec_port_set_current_limit};
 struct tcpm_port t={.tcpc=&tc,.supply_voltage=5000,.current_limit=500,.req_current_limit=3000,.req_supply_voltage=9000};
 regs[TB371FC_SMB5_PERPH_TYPE]=TB371FC_SMB5_CHGR_TYPE;
 assert(!tb371fc_smb5_set_sink(&p,&tc,true));
 assert(!set(500,5000));
#ifdef BEFORE
 apply(&t,true);
 assert(t.explicit_contract&&t.state==SNK_READY&&ICL==500&&t.supply_voltage==5000&&notices==0);
 puts("BEFORE delayed VBUS: READY without programming 9V");
 fault=TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE;
 apply(&t,false);
 assert(t.explicit_contract&&t.state==SNK_READY&&t.supply_voltage==9000&&ICL==500);
 puts("BEFORE failed allowance: READY and published 9V");
#else
 int faults[]={TB371FC_SMB5_PERPH_TYPE,TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE,
  TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG,TB371FC_SMB5_USBIN_ICL_CFG,
  TB371FC_SMB5_AICL_ICL_STATUS,TB371FC_SMB5_USBIN_ICL_OPTIONS_REG,TB371FC_SMB5_CMD_ICL_OVERRIDE_REG};
 for(int d=0;d<2;d++){
  for(unsigned int i=0;i<sizeof(faults)/sizeof(*faults);i++){
   assert(!tcpm_set_current_limit(&t,500,5000));
   t.aug_supply_req_pending=true;t.explicit_contract=true;t.req_supply_voltage=9000;t.req_current_limit=3000;
   unsigned int a=notices,b=thresholds;int completions=t.aug_supply_req_complete;
   fault=faults[i];apply(&t,d);
   assert(!t.explicit_contract && t.state==ERROR_RECOVERY);
   assert(t.supply_voltage==5000 && t.current_limit==500 && notices==a && thresholds==b);
   assert(!t.aug_supply_req_pending && t.aug_supply_req_status==-EIO && t.aug_supply_req_complete==completions+1);
   assert(!p.vbus_lock);
   fault=-1;
   assert(!tb371fc_smb5_set_sink(&p,&tc,false));
   assert(!tb371fc_smb5_set_sink(&p,&tc,true));
   apply(&t,d);assert(t.state==SNK_READY&&t.explicit_contract&&ICL==2650&&over&&thresholds==b+1);
  }
  t.req_supply_voltage=12000;t.req_current_limit=2500;apply(&t,d);
  assert(t.supply_voltage==12000 && ICL==2000 && over && !aicl);
  t.req_current_limit=250;apply(&t,d);assert(ICL==250);
  t.req_supply_voltage=5000;t.req_current_limit=500;apply(&t,d);
  assert(t.state==SNK_READY && ICL==500 && !over);
  printf("5V direct d=%d allowance=%x AICL=%x\n",d,allow,aicl);
  threshold_fault=-EIO;t.aug_supply_req_pending=true;apply(&t,d);
  assert(t.state==ERROR_RECOVERY&&!t.explicit_contract&&t.aug_supply_req_status==-EIO);
  threshold_fault=0;tc.set_current_limit=NULL;apply(&t,d);
  assert(t.state==SNK_READY&&t.explicit_contract&&t.supply_voltage==5000);
  tc.set_current_limit=qcom_pmic_typec_port_set_current_limit;
  fault=TB371FC_SMB5_PERPH_TYPE;assert(tcpm_set_current_limit(&t,0,0)==-EIO&&!t.supply_voltage&&!t.current_limit);fault=-1;
 }
 puts("PASS both orders, 14 injected errors, retry, cap, low contract, threshold failure, optional callback, detach");
#endif
 return 0;
}
'''
for path,name in [(sys.argv[1],'contract-before.c'),(sys.argv[2],'contract-after.c')]:
 s=Path(path).read_text(encoding='utf8')
 def part(first,last,within=''):
  start=s.index(first,s.index(within))
  return s[start:s.index(last,start)]
 setter=part('static int tcpm_set_current_limit(', 'static int tcpm_set_attached_state(')
 handlers=part('static void tcpm_aug_supply_req_complete(', 'static void tcpm_pd_ctrl_request(')
 ctrl=part('case SNK_TRANSITION_SINK:', 'case PR_SWAP_SRC_SNK_SOURCE_OFF_CC_DEBOUNCED:', 'case PD_CTRL_PS_RDY:')
 on=part('case SNK_TRANSITION_SINK_VBUS:', 'case SNK_DISCOVERY:', 'static void _tcpm_pd_vbus_on(')
 def wrap(n,b):return 'static void '+n+'(struct tcpm_port *port){switch(port->state){'+b+'default:assert(0);}}\n'
 Path(name).write_text(board+common+setter+handlers+wrap('ps_rdy',ctrl)+wrap('vbus_on',on)+cases,encoding='utf8')