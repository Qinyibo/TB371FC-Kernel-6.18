"""Produce a small change to the 0014 transition handler. Exercise actual before/after paths."""
from pathlib import Path
import difflib,subprocess as sp,sys,hashlib,re
v=Path(__file__).resolve().parent
r=v.parent/'round1'
o=v.parent/'review-01a28ecc'
k=Path(sys.argv[1]).resolve()
dir=Path('drivers/usb/typec/tcpm')
before=(k/dir/'tcpm.c').read_text()
assert hashlib.sha256(before.encode()).hexdigest()=='87980b13d422e2a3c6b2ddd4ff78c469c60b6d50aeef8e714d932d6955c76080'
def extract(text,start,end,where=''):
 i=text.index(start,text.index(where))
 return text[i:text.index(end,i)]
end='static void tcpm_pd_ctrl_request('
old=extract(before,'/* Both PS_RDY arrival orders',end)
new='''static void tcpm_abort_sink_transition(struct tcpm_port *port, int ret)
{
\ttcpm_log_force(port, "Failed to apply sink limit: %d", ret);
\tport->explicit_contract = false;
\ttcpm_aug_supply_req_complete(port, ret);
\ttcpm_set_state(port, ERROR_RECOVERY, 0);
}

'''+old[:old.index('\treturn;\n\nerror:')].replace('if (ret && port->tcpc->set_current_limit)\n\t\tgoto error;', '''if (ret && port->tcpc->set_current_limit) {
\t\ttcpm_abort_sink_transition(port, ret);
\t\treturn;
\t}''').replace('if (ret)\n\t\tgoto error;', '''if (ret) {
\t\ttcpm_abort_sink_transition(port, ret);
\t\treturn;
\t}''')+'}\n\n'
after=before.replace(old,new)
for limit in ['PD_I_SNK_STBY_MA','stdby_ma']:
 match=re.search(r'(?m)^(\t+)tcpm_set_current_limit\(port, '+limit+r',\n[ \t]+port->supply_voltage\);',after)
 assert match
 ind=match[1];line=ind+'ret = tcpm_set_current_limit(port, '+limit+','
 col=line.expandtabs(8).index('(')+1
 text=line+'\n'+'\t'*(col//8)+' '*(col%8)+'port->supply_voltage);\n'+ind+'if (ret && port->tcpc->set_current_limit) {\n'+ind+'\ttcpm_abort_sink_transition(port, ret);\n'+ind+'\tbreak;\n'+ind+'}'
 after=after.replace(match[0],text)
f=(dir/'tcpm.c').as_posix()
(v/'10B-after-0014.patch').write_bytes(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),'a/'+f,'b/'+f)).encode())
Path('after.c').write_text(after)
print('tcpm source',hashlib.sha256(after.encode()).hexdigest())
sp.run([sys.executable,'-B',str(o/'pd-pair.py'),r,k],check=True)
for phase,src in [('prev',before),('next',after)]:
 srcfile='after.c' if phase=='next' else k/dir/'tcpm.c'
 sp.run([sys.executable,'-B',str(o/'pd-transition-test.py'),r/'board'/dir/'tcpm.c',srcfile,'joined.c'],check=True)
 body=Path('contract-after.c').read_text()
 body=body.replace('struct {bool active;} pps_data;', 'struct {bool active;} pps_data,spr_avs_data;')
 body='#define delayed_work_pending(w) ((w)->work.queued)\n'+body
 part=extract(src,'case SNK_TRANSITION_SINK:', 'case SNK_TRANSITION_SINK_VBUS:', 'static void run_state_machine(')
 pd=(k/'include/linux/usb/pd.h').read_text()
 defs='\n'.join(re.search('^#define '+name+r'\s+.*$',pd,re.M)[0] for name in ['PD_P_SNK_STDBY_MW','PD_I_SNK_STBY_MA','SPR_AVS_AVS_SMALL_STEP_V'])
 extra=r'''
#undef tcpm_set_state
#define tcpm_set_state(p,s,d) ((p)->state=(s))
#define hard_reset_state(p) 99
/* Same before and after. Only the actual state-machine case below varies. */
#define abs(x) __builtin_abs((int)(x))
static void standby(struct tcpm_port *port){
 int ret __attribute__((unused));
 switch(port->state){
'''+part+r'''
 default:assert(0);
 }
}
static void extra_cases(void){
 struct pmic_typec_port p={0};struct pmic_typec pm={&p};
 struct tcpc_dev tc={&pm,false,qcom_pmic_typec_port_set_current_limit};
 struct tcpm_port t={.tcpc=&tc,.supply_voltage=5000,.current_limit=3000,.req_current_limit=2000,.req_supply_voltage=9000};
 regs[TB371FC_SMB5_PERPH_TYPE]=TB371FC_SMB5_CHGR_TYPE;
 assert(!tb371fc_smb5_set_sink(&p,&tc,true));
 for(int avs=0;avs<2;avs++){
  t.spr_avs_data.active=avs;
  for(int opt=0;opt<2;opt++){
   t.state=SNK_TRANSITION_SINK;t.aug_supply_req_pending=true;t.explicit_contract=true;
   t.supply_voltage=5000;t.current_limit=3000;
   tc.set_current_limit=opt?NULL:qcom_pmic_typec_port_set_current_limit;
   fault=TB371FC_SMB5_USBIN_ICL_CFG;
   int old=t.aug_supply_req_complete;
   unsigned n=notices;
   standby(&t);
   if(!opt){
    printf("standby fault: AVS=%d recovery=%d pending=%d notices=%u\n",avs,t.state==ERROR_RECOVERY,t.aug_supply_req_pending,notices-n);
#ifdef FIX
    assert(t.state==ERROR_RECOVERY&&!t.explicit_contract&&!t.aug_supply_req_pending);
    assert(t.aug_supply_req_status==-EIO&&t.aug_supply_req_complete==old+1&&notices==n);
    tcpm_aug_supply_req_complete(&t,-EPROTO);
    assert(t.aug_supply_req_complete==old+1&&t.aug_supply_req_status==-EIO);
#else
    assert(t.state==99&&t.explicit_contract&&t.aug_supply_req_pending&&t.aug_supply_req_complete==old);
#endif
   }else assert(t.current_limit==500&&t.state==99);
   fault=-1;
  }
 }
 tc.set_current_limit=qcom_pmic_typec_port_set_current_limit;
 for(int d=0;d<2;d++){
  t.aug_supply_req_pending=true;t.explicit_contract=false;t.spr_avs_data.active=false;
  int old=t.aug_supply_req_complete;
  threshold_fault=-EIO;apply(&t,d);threshold_fault=0;
  assert(t.state==ERROR_RECOVERY&&!t.explicit_contract&&t.aug_supply_req_status==-EIO);
  tcpm_aug_supply_req_complete(&t,-EPROTO);assert(t.aug_supply_req_complete==old+1);
  assert(!tb371fc_smb5_set_sink(&p,&tc,false));
  fault=TB371FC_SMB5_PERPH_TYPE;
  assert(tcpm_set_current_limit(&t,0,0)==-EIO&&!t.current_limit&&!t.supply_voltage);
  fault=-1;
  assert(!tb371fc_smb5_set_sink(&p,&tc,true));
  apply(&t,d);assert(t.state==SNK_READY&&t.explicit_contract&&t.supply_voltage==9000);
 }
 puts("PASS optional limit, error completion once, reset and reentry");
}
'''
 body=body.replace('int main(void){',defs+'\n'+extra+'\nint main(void){\n extra_cases();\n notices=thresholds=0;')
 Path(phase+'.c').write_text(body)
sp.run([sys.executable,'-B',str(o/'test-rx.py'),r,k],check=True)
fixture=Path('rx.c')
text=fixture.read_text().replace('#define dev_vdbg(...) ((void)0)', '#define dev_vdbg(d,...) ((void)(d))').replace('int valid=(n==1+4*cnt);','unsigned int valid=(n==1+4*cnt);')
fixture.write_text(text)
