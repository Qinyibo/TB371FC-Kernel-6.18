"""python3 pps.py /path/to/round1 then gcc -std=gnu11 stop.c -o stop && ./stop"""
import sys,re,hashlib
from pathlib import Path
f=Path(sys.argv[1])/'pps/tb371fc_smb1396_pps.c'
print(hashlib.sha256(f.read_bytes()).hexdigest())
s=f.read_text()
def span(a,b):
 i=s.index(a)
 return s[i:s.index(b,i)]
c=r'''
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
struct tb371fc_smb1396 {int state,hw_state,ws,req_vbus_mv,req_ibus_ma,vbus_low_ticks,cooldown_ticks,cp_psy;bool switcher_en,pps_unsupported,ws_held,was_disabled;const char *stop_reason;};
struct power_supply {int online;};
static int fault,writes,held,requests,inits;
static bool enable;
'''
c+='\n'.join(re.findall(r'^#define\s+(?:TCPM_PSY_\w+|EN_SWITCHER|PRE_EN_DCDC|SMB1396_MISC_SL_SWITCH_EN_REG|SMB1396_MODE_STATUS_REG)\b.*$',s,re.M))
c+=r'''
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
'''
c+=span('static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode)\n{','static int smb_read_status(')
c+='static void gate(struct tb371fc_smb1396 *chip,struct power_supply *tcpm_psy){int rc,tcpm_online;void *bat_psy,*usb_psy;\n'
c+=span('if (chip->state == CP_STOPPING) {','if (psy_get_int(bat_psy,')
c+='out_resched: return;}\n'
c+=r'''
int main(void){
 struct tb371fc_smb1396 p={0};struct power_supply t={1};
 for(int i=0;i<100;i++)gate(&p,&t);
 assert(!writes&&!requests&&!inits);
 puts("PASS idle disabled 100 polls no writes");
 enable=true;gate(&p,&t);assert(inits==1&&p.hw_state==SMB_HW_INIT_FAILED);
 for(int i=0;i<100;i++)gate(&p,&t);
 assert(inits==1);puts("PASS init failure latched for 100 polls");
 enable=false;gate(&p,&t);enable=true;gate(&p,&t);assert(inits==2);enable=false;
 puts("PASS rearm after observed disabled poll");
 for(int i=1;i<=8;i++){
  p.hw_state=SMB_HW_READY;fault=i;t.online=2;p.state=CP_ACTIVE;p.ws=1;p.switcher_en=true;
  int old=requests;gate(&p,&t);
  assert(p.state==CP_STOPPING&&p.ws_held&&held==1);
  if(i<=5)assert(p.switcher_en&&requests==old);
  fault=0;gate(&p,&t);
  assert(!p.switcher_en&&!p.ws_held&&!held&&t.online==1&&(p.state==CP_IDLE||p.state==CP_COOLDOWN));
 }
 puts("PASS eight fault modes pending then recovery");
 t.online=0;p.state=CP_ACTIVE;p.switcher_en=true;gate(&p,&t);
 assert(!p.switcher_en&&p.state==CP_IDLE&&!held);
 puts("PASS offline stop");
 return 0;
}
'''
Path('stop.c').write_text(c)
hot='\n'.join(re.findall(r'^#define SAFE_TEMP_.*$',s,re.M))
hot+='\nstatic void thermal(struct tb371fc_smb1396 *chip,struct power_supply *tcpm_psy,int temp_dc){\n'
hot+=span('if (temp_dc >= SAFE_TEMP_CUTOFF_DECI_C','if (chip->last_fault_sts &')
hot+='out_resched: return;}\n'
cases=r"""
 p.state=CP_ACTIVE;p.switcher_en=true;t.online=2;
 thermal(&p,&t,SAFE_TEMP_CUTOFF_DECI_C);assert(p.state==CP_COOLDOWN&&!p.switcher_en&&t.online==1);
 puts("PASS cutoff triggers stop");
 p.state=CP_IDLE;p.hw_state=SMB_HW_UNINIT;p.switcher_en=true;enable=true;
 int old=writes,tries=inits,req=requests;
 id_rc=-ENODEV;gate(&p,&t);
 assert(p.hw_state==SMB_HW_INIT_FAILED&&writes==old&&tries==inits&&requests==req&&!held);
 id_rc=0;t.online=2;
 for(int i=1;i<=5;i++){
  p.hw_state=SMB_HW_UNINIT;p.switcher_en=true;enable=true;fault=i;
  gate(&p,&t);int mark=writes,after=inits;
  assert(p.state==CP_STOPPING&&held==1&&p.hw_state==SMB_HW_INIT_FAILED);
  enable=false;
  for(int j=0;j<100;j++)gate(&p,&t);
  assert(writes==mark+100&&held==1&&p.state==CP_STOPPING&&inits==after);
  fault=0;gate(&p,&t);
  assert(!p.switcher_en&&!held&&p.state==CP_IDLE&&p.hw_state==SMB_HW_INIT_FAILED);
  assert(requests==req&&t.online==2);
  enable=true;
  for(int j=0;j<100;j++)gate(&p,&t);
  assert(inits==after&&writes==mark+101);
 }
 puts("PASS unknown ID zero writes, 5 rollback faults x 100 pending polls, recovery, no foreign contract writes, no automatic reinit");
"""
Path('stop.c').write_text(c.replace('int main(void)',hot+'int main(void)').replace(' puts("PASS offline stop");',' puts("PASS offline stop");'+cases))
