"""Run the actual BC1.2 decision and role code against controllable host doubles."""
from pathlib import Path
import re,subprocess,tempfile
N=Path.cwd()
T=N/'src/drivers/usb/typec/tcpm'
q=(T/'qcom/qcom_pmic_typec_port.c').read_text()
t=(T/'tcpm.c').read_text()
d=(N/'src/drivers/usb/dwc3/core.c').read_text()
g=(N/'src/drivers/usb/dwc3/gadget.c').read_text()
assert 'usb_udc_vbus_handler(dwc->gadget, vbus);' in d
assert 'dwc3_role_vbus(dwc) == 0' in g and 'dwc3_switched_set_role' in d
def fun(code,name):
 start=re.search(r'^(?:static )?(?:int|u32|bool|void|enum power_supply_usb_type) '+name+r'\(',code,re.M).start()
 return code[start:code.index('\n}',start)+2]+'\n'
hdr=r'''
#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#define ENOTSUPP 524
#include <stdio.h>
#include <assert.h>
#include <string.h>
#define BIT(n) (1U<<(n))
#define GENMASK(h,l) (((1U<<((h)-(l)+1))-1)<<(l))
#define READ_ONCE(x) (x)
#define min(a,b) ((a)<(b)?(a):(b))
#define container_of(p,t,m) ((t*)((char*)(p)-offsetof(t,m)))
#define tcpc_to_tcpm(tcpc) (tcpc)
#define dev_info(...) ((void)0)
#define dev_err(...) ((void)0)
#define typec_set_data_role(...) ((void)0)
#define typec_set_pwr_role(...) ((void)0)
#define mutex_lock(...) ((void)0)
#define mutex_unlock(...) ((void)0)
#define time_before(a,b) ((long)((a)-(b)) < 0)
#define msecs_to_jiffies(a) (a)
#define kthread_queue_delayed_work(w,q,ms) (polls++)
#define kthread_mod_delayed_work(w,q,ms) (mods++)
#define tcpm_cc_is_sink(c) ((c)==TYPEC_CC_RP_DEF || (c)==TYPEC_CC_RP_1_5 || (c)==TYPEC_CC_RP_3_0)
typedef uint32_t u32;
enum power_supply_usb_type { POWER_SUPPLY_USB_TYPE_UNKNOWN=0, POWER_SUPPLY_USB_TYPE_SDP=1, POWER_SUPPLY_USB_TYPE_DCP=2, POWER_SUPPLY_USB_TYPE_CDP=3, POWER_SUPPLY_USB_TYPE_C=5 };
enum usb_role {USB_ROLE_NONE,USB_ROLE_DEVICE,USB_ROLE_HOST};
enum typec_role {TYPEC_SINK,TYPEC_SOURCE};
enum typec_data_role {TYPEC_DEVICE,TYPEC_HOST};
enum typec_orientation {TYPEC_ORIENTATION_NORMAL,TYPEC_ORIENTATION_REVERSE};
enum {TYPEC_POLARITY_CC1,TYPEC_POLARITY_CC2,TYPEC_PORT_DRD,TYPEC_PORT_DFP,TYPEC_PORT_UFP,TYPEC_CC_OPEN,TYPEC_CC_RP_DEF,TYPEC_CC_RP_1_5,TYPEC_CC_RP_3_0,SNK_ATTACHED,SNK_HARD_RESET_SINK_OFF,TYPEC_STATE_USB};
struct pmic_typec_port {int base; bool debouncing_cc; void *regmap;};
struct tcpc_dev {
 struct pmic_typec_port *pmic_typec_port;
 int (*set_roles)(struct tcpc_dev*, bool,enum typec_role,enum typec_data_role);
 int (*set_orientation)(struct tcpc_dev*, enum typec_orientation);
 void (*set_partner_usb_comm_capable)(struct tcpc_dev*,bool);
};
struct kthread_work {int idle;};
struct tcpm_port {
 int polarity,cc1,cc2,state;
 struct {int data;} typec_caps;
 struct {struct kthread_work work;} bc12_work;
 int (*get_bc12_type)(struct tcpc_dev*);
 unsigned long bc12_deadline;
 bool registered,bc12_pending,bc12_parked,attached,vbus_present,pd_capable;
 enum typec_role pwr_role;
 enum typec_data_role data_role;
 int role_sw;
 struct tcpc_dev *tcpc;
};
static unsigned long jiffies;
static int polls,mods,invalid=-1,roleval,fail_mux;
static unsigned int r[65536];
static int regmap_read(void*m,int a,unsigned int *v) {assert(a>=0 && a<65536);if (a==invalid)return -EIO; *v=r[a];return 0;}
static int roles(struct tcpc_dev*c,bool a,enum typec_role p,enum typec_data_role d) {return 0;}
static int usb_role_switch_set_role(int s,enum usb_role role) {assert(s);roleval=role;return 0;}
static int tcpm_mux_set(struct tcpm_port*p,int s,enum usb_role r,enum typec_orientation o) {if (fail_mux)return -EINVAL;roleval=r;return 0;}
#define tcpm_log(...) ((void)0)
'''
for src in (q,t):
 for line in src.splitlines():
  if re.match(r'^#define (?:TB371FC_SMB5_|TCPM_BC12_|TYPEC_MISC_STATUS_REG\b|TYPEC_SNK_STATUS_REG\b|TYPEC_VBUS_|TYPEC_WATER_DETECTION_STATUS\b|CC_ATTACHED\b|SNK_SRC_MODE\b|DETECTED_SNK_TYPE_MASK\b|SNK_RP_STD\b|TYPEC_LEGACY_CABLE_STATUS\b|LEGACY_CABLE_STATUS_REG\b)',line) and not line.endswith('\\'):
   hdr+=line+'\n'
for name in ['tb371fc_smb5_verify','tb371fc_icl_ma','tb371fc_smb5_usb_type','tb371fc_smb5_apsd_icl_ma','tb371fc_smb5_default_rp','tb371fc_get_bc12_type']:hdr+=fun(q,name)
for name in ['tcpm_port_is_disconnected','tcpm_bc12_work','tcpm_set_roles','tcpm_set_partner_usb_comm_capable']:hdr+=fun(t,name)
tests=r'''
static struct pmic_typec_port pm={.base=0x1500};
static struct tcpc_dev tc={.pmic_typec_port=&pm,.set_roles=roles};
static struct tcpm_port p;
static void step(void) {tcpm_bc12_work(&p.bc12_work.work);}
static void init(unsigned int status, unsigned int res,int cc) {
 p=(struct tcpm_port){.tcpc=&tc,.registered=true,.get_bc12_type=tb371fc_get_bc12_type,.role_sw=1,.typec_caps.data=TYPEC_PORT_DRD,.vbus_present=true,.state=SNK_ATTACHED,.cc1=cc,.cc2=TYPEC_CC_OPEN};
 memset(r,0,sizeof(r));invalid=-1;fail_mux=polls=mods=0;pm.debouncing_cc=false;
 r[TB371FC_SMB5_PERPH_TYPE]=TB371FC_SMB5_CHGR_TYPE;
 r[0x150b]=0x29;r[0x1506]=0x08;r[0x150d]=0x06;r[0x1307]=status;r[0x1308]=res;
 jiffies=100;
}
static void attach(void) {
 assert(tcpm_set_roles(&p,true,TYPEC_STATE_USB,TYPEC_SINK,TYPEC_DEVICE)==0);p.attached=true;
}
int main(void) {
 for (int i=0;i<128;i++){
  init(1,i,TYPEC_CC_RP_DEF);attach();assert(roleval==USB_ROLE_NONE && p.bc12_pending);step();
  int dcp=i==8 || i==40 || i==72;
  int grant=i==4 || dcp;
  assert(tb371fc_smb5_apsd_icl_ma(i)==(grant?1500:500));
  if(i!=1 && i!=4)assert(roleval==USB_ROLE_NONE);
  jiffies+=1300;step();
  assert(roleval==(dcp?USB_ROLE_NONE:USB_ROLE_DEVICE));
  for(int ma=1;ma<=3000;ma+=7) {
   assert(tb371fc_icl_ma(ma,5000,tb371fc_smb5_apsd_icl_ma(i),0)==(unsigned)ma);
   assert(tb371fc_icl_ma(ma,12000,0,0)<=2000);
   assert(tb371fc_icl_ma(ma,9000,0,0)<=2666);
   assert(tb371fc_icl_ma(ma,5000,1500,1)<=500);
  }
 }
 puts("PASS all 128 classifications, SDP/CDP, DCP/QC, FLOAT/OCP, current ceilings");
 init(0,0,TYPEC_CC_RP_DEF);attach();step();assert(polls==1 && roleval==0);
 p.state=SNK_HARD_RESET_SINK_OFF;tcpm_set_roles(&p,false,TYPEC_STATE_USB,TYPEC_SINK,TYPEC_DEVICE);
 assert(roleval==0 && p.bc12_pending);r[0x1307]=1;r[0x1308]=8;step();assert(!p.bc12_pending && p.bc12_parked && roleval==0);
 tcpm_set_roles(&p,true,TYPEC_STATE_USB,TYPEC_SINK,TYPEC_DEVICE);assert(roleval==0);
 p.pd_capable=true;tcpm_set_partner_usb_comm_capable(&p,true);step();assert(roleval==USB_ROLE_DEVICE);
 init(0,0,TYPEC_CC_RP_DEF);attach();step();jiffies+=1300;step();assert(roleval==USB_ROLE_DEVICE);
 for(int i=0;i<13;i++) {
  init(1,1,TYPEC_CC_RP_DEF);attach();
  switch(i){
  case 0:p.attached=false;break;case 1:p.cc1=TYPEC_CC_OPEN;break;case 2:p.vbus_present=false;break;
  case 3:r[0x150b]=0;break;case 4:r[0x150b]|=TYPEC_VBUS_ERROR_STATUS;break;
  case 5:r[0x150b]|=TYPEC_WATER_DETECTION_STATUS;break;case 6:r[0x150b]|=SNK_SRC_MODE;break;
  case 7:invalid=0x1308;break;case 8:p.registered=false;break;case 9:pm.debouncing_cc=true;break;
  case 10:p.data_role=TYPEC_HOST;break;case 11:p.pwr_role=TYPEC_SOURCE;break;case 12:r[0x1506]=0;break;
  }
  step();jiffies+=1350;step();assert(roleval==0);
 }
 puts("PASS 13 negative states, bounded timeout, repeated sink role and late PD data");
 init(0,0,TYPEC_CC_RP_DEF);attach();step();tcpm_set_roles(&p,true,TYPEC_STATE_USB,TYPEC_SINK,TYPEC_HOST);step();assert(roleval==USB_ROLE_HOST);
 init(0,0,TYPEC_CC_RP_DEF);p.get_bc12_type=NULL;attach();assert(roleval==USB_ROLE_DEVICE);
 for (int i=TYPEC_CC_RP_1_5;i<=TYPEC_CC_RP_3_0;i++){init(1,8,i);attach();assert(roleval==USB_ROLE_DEVICE && !p.bc12_pending);}
 init(1,1,TYPEC_CC_RP_DEF);p.polarity=TYPEC_POLARITY_CC2;p.cc2=p.cc1;p.cc1=TYPEC_CC_OPEN;attach();step();assert(roleval==USB_ROLE_DEVICE);
 init(1,1,TYPEC_CC_RP_DEF);fail_mux=1;assert(tcpm_set_roles(&p,true,TYPEC_STATE_USB,TYPEC_SINK,TYPEC_DEVICE)<0 && !p.bc12_pending);
 puts("PASS DR_SWAP cancellation, opt out, Rp 1.5/3, CC2 and mux failure");
}
'''
with tempfile.TemporaryDirectory(dir=N) as tmp:
 out=Path(tmp)/'logic'
 p=subprocess.run(['gcc','-std=gnu11','-Wall','-Werror','-O2','-x','c','-o',str(out),'-'],input=(hdr+tests).encode())
 if p.returncode:raise SystemExit(p.returncode)
 subprocess.run([str(out)],check=True)
