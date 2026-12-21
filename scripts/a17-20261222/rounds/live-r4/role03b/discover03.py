"""Host-only tests compiled with the production TCPM work function and reset preamble."""
import re,subprocess as sp,tempfile,sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
def func(sig):
 a=s.index(sig)
 return s[a:s.index('\n}',a)+2]
f=func('static void tcpm_send_discover_work(struct kthread_work *work)\n{')
r=func('static void tcpm_reset_port(struct tcpm_port *port)\n{').split('\tport->bc12_pending')[0]+'}'
assert 'if (usb_role == USB_ROLE_HOST)\n\t\tport->host_role_deadline = jiffies + msecs_to_jiffies(PD_ROLE_SWAP_TIMEOUT);' in s
head=r"""
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include <limits.h>
enum {TYPEC_DEVICE,TYPEC_HOST,TYPEC_PORT_DRD,TYPEC_PORT_DFP,USB_ROLE_HOST,USB_ROLE_NONE,USB_ROLE_DEVICE,SNK_READY,SRC_READY,SRC_VDM_IDENTITY_REQUEST,OTHER,PD_REV20,PD_REV30,TCPC_TX_SOP,TCPC_TX_SOP_PRIME,USB_SID_PD,CMD_DISCOVER_IDENT};
static unsigned long jiffies;
static int delays, sent, timedout, stopped, role, checks, locked;
struct kthread_work {int val;};
struct tcpm_port {
 struct kthread_work send_discover_work; int send_discover_timer;
 bool send_discover,send_discover_prime,vdm_sm_running;
 unsigned long host_role_deadline;
 int state, data_role, negotiated_rev, tx_sop_type;
 void *role_sw; struct {int data;} typec_caps;
};
#define container_of(ptr,type,member) ((type*)(ptr))
#define time_before(a,b) ((long)((a)-(b))<0)
#define dev_err(...) (++timedout)
#define tcpm_log(...) ((void)0)
#define hrtimer_cancel(t) (++stopped)
#define mutex_lock(p) assert(++locked==1)
#define mutex_unlock(p) assert(--locked==0)
#define SEND_DISCOVER_RETRY_MS 100
#define usb_role_switch_get_role(p) (assert(locked), checks++,role)
#define mod_send_discover_delayed_work(p,d) do{assert(locked && d==100);delays++;}while(0)
#define tcpm_send_vdm(...) do{assert(locked);sent++;}while(0)
"""
body=r"""
int main(void){
 int n=0;
 for(int snk=0;snk<=1;snk++)for(int ufp=0;ufp<=1;ufp++)
 for(int drd=0;drd<=1;drd++)for(int sw=0;sw<=1;sw++)for(int sop=0;sop<=1;sop++)
 for(int pending=0;pending<=1;pending++)for(int done=0;done<=1;done++)
 for(int past=0;past<=1;past++)for(int busy=0;busy<=1;busy++)for(int wrap=0;wrap<=1;wrap++){
  struct tcpm_port p={.state=snk?SNK_READY:SRC_READY,.data_role=ufp?TYPEC_DEVICE:TYPEC_HOST,
    .negotiated_rev=PD_REV30,.typec_caps={drd?TYPEC_PORT_DRD:TYPEC_PORT_DFP},.vdm_sm_running=busy,
    .send_discover=pending&&sop,.send_discover_prime=pending&&!sop,.tx_sop_type=sop?TCPC_TX_SOP:TCPC_TX_SOP_PRIME,
    .role_sw=sw?&checks:NULL,.host_role_deadline=wrap?4UL:1000UL};
  jiffies=p.host_role_deadline-(past?0:10); role=done?USB_ROLE_HOST:USB_ROLE_NONE;
  delays=sent=timedout=checks=stopped=0;
  tcpm_send_discover_work(&p.send_discover_work);
  bool gate=pending&&!busy&&snk&&!ufp&&drd&&sw&&sop;
  assert(!locked && checks==gate);
  assert(timedout==(gate&&!done&&past));
  assert(delays==((busy&&pending)||(gate&&!done&&!past)));
  assert(sent==(pending&&!busy&&(!gate||done)));
  if(gate&&!done&&!past){
   role=USB_ROLE_HOST;
   tcpm_send_discover_work(&p.send_discover_work);assert(sent==1);
  }
  tcpm_reset_port(&p);assert(stopped==1&&!p.send_discover&&!p.send_discover_prime);
  int old=sent;
  tcpm_send_discover_work(&p.send_discover_work);assert(sent==old&&!locked);
  n++;
 }
 printf("PASS %d discovery combinations. Ready vs pending, both power/data roles, SOP and prime, busy or detached, timeout, jiffies wrap. No post-reset sends.\n",n);
 struct tcpm_port p={.state=SNK_READY,.negotiated_rev=PD_REV20,.data_role=TYPEC_DEVICE,.send_discover=true};
 sent=delays=0;
 tcpm_send_discover_work(&p.send_discover_work);
 assert(!sent&&!delays&&!p.send_discover);
 puts("PASS PD2 UFP no discovery.");
}
"""
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'host.c';p.write_text('\n'.join([head,r,f,body]))
 e=Path(d)/'host'
 sp.run(['cc','-std=gnu11','-O2','-Wall','-Werror',str(p),'-o',str(e)],check=True)
 sp.run([str(e)],check=True)
