"""Run with round1 path. Generate C for the original and additional cases, without editing board code."""
from pathlib import Path
import sys,hashlib
base=Path(sys.argv[1])
tcpm=(base/'board/drivers/usb/typec/tcpm/tcpm.c').read_text(encoding='utf8')
source=Path(sys.argv[2]).read_text(encoding='utf8')
assert source==(base/'charge/qcom_pmic_typec_port.c').read_text(encoding='utf8')
for f in (base/'power-test.py',base/'charge/0010-typec-contract-priority.patch',base/'board/drivers/usb/typec/tcpm/tcpm.c'):
 print(f.name,hashlib.sha256(f.read_bytes()).hexdigest())
script=(base/'power-test.py').read_text(encoding='utf8')
ns={'source':source}
exec(script[script.index('def span('):script.index('with tempfile.TemporaryDirectory()')],ns)
body=ns['body']
Path('original.c').write_text(body)
pre=r"""
enum typec_cc_status { TYPEC_CC_OPEN,TYPEC_CC_RA,TYPEC_CC_RD,TYPEC_CC_RP_DEF,TYPEC_CC_RP_1_5,TYPEC_CC_RP_3_0 };
struct fn {u32 (*get_current_limit)(struct fn *);};
struct tcpm_port {bool polarity;enum typec_cc_status cc1,cc2;struct fn *tcpc;};
"""+tcpm[tcpm.index('static u32 tcpm_get_current_limit('):tcpm.index('static int tcpm_set_current_limit(')]
probe=r"""
 struct fn ops={0};
 struct tcpm_port tp={.tcpc=&ops};
 for(int pol=0;pol<=1;pol++){
  tp.polarity=pol;
  for(int cc=0;cc<6;cc++){
   tp.cc1=pol?TYPEC_CC_OPEN:cc;
   tp.cc2=pol?cc:TYPEC_CC_OPEN;
   u32 lim=tcpm_get_current_limit(&tp);
   assert(!set(lim,5000));
   detect(TB371FC_SMB5_APSD_DCP_BIT);
   printf("pol=%d cc=%s request=%u allowed=%d ICL=%u\n",pol,((const char*[]){"OPEN","RA","RD","DEF","1.5","3.0"})[cc],lim,p.apsd_allowed,ICL);
  }
 }
 for(u32 ma=50;ma<=500;ma+=50){
  assert(!set(0,5000));assert(!set(ma,5000));
  unsigned int before=writes;
  for(int i=0;i<128;i++)detect(i);
  assert(before==writes && ICL==ma && !p.apsd_allowed);
 }
 assert(!set(0,9000)&&!p.apsd_allowed&&ICL==0);
 assert(!set(0,5000));
 fault=TB371FC_SMB5_PERPH_TYPE;
 assert(tb371fc_smb5_set_sink(&p,&tc,false)==-EIO);
 fault=-1;
 unsigned int before=writes;
 detect(TB371FC_SMB5_APSD_DCP_BIT);
 printf("detach EIO then late DCP: sink=%d allowed=%d new_writes=%u ICL=%u\n",p.sink_enabled,p.apsd_allowed,writes-before,ICL);
 puts("PASS explicit low limit 10 x 128 and zero at 9V");
"""
Path('edge.c').write_text(body.replace('int main(void)',pre+'\nint main(void)').replace(' puts("PASS',probe+'\n puts("PASS'))
