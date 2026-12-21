"""Compile the TCPM functions and DR_SWAP cases from each input. Hardware is mocked."""
from pathlib import Path
import sys, subprocess, tempfile, re
preamble=r"""
#include <stdio.h>
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <string.h>
#define ENOTSUPP 524
#define IS_ERR(x) ((x)==NULL)
#define tcpm_log(...) ((void)0)
#define complete(x) (++*(x))
#define TCPM_BC12_TIMEOUT_MS 1250
#define PD_ROLE_SWAP_TIMEOUT 10000
static unsigned long jiffies=100;
#define msecs_to_jiffies(x) (x)
#define kthread_mod_delayed_work(...) ((void)0)
#define ready_state(p) ((p)->pwr_role == TYPEC_SOURCE ? SRC_READY : SNK_READY)
enum typec_orientation { TYPEC_ORIENTATION_NONE, TYPEC_ORIENTATION_NORMAL, TYPEC_ORIENTATION_REVERSE };
enum usb_role { USB_ROLE_NONE, USB_ROLE_HOST, USB_ROLE_DEVICE };
enum typec_role {TYPEC_SINK,TYPEC_SOURCE};
enum typec_data_role {TYPEC_DEVICE,TYPEC_HOST};
enum tcpm_state { DR_SWAP_ACCEPT, DR_SWAP_SEND, DR_SWAP_SEND_TIMEOUT, DR_SWAP_CHANGE_DR, ERROR_RECOVERY, PORT_RESET, SNK_READY, SRC_READY, SNK_ATTACHED, DETACHED };
enum { TYPEC_PORT_DRD,TYPEC_PORT_DFP,TYPEC_POLARITY_CC1=0,TYPEC_STATE_USB=1,TYPEC_CC_RP_DEF=3,PD_REV20=1,PD_REV30=2,TCPC_TX_SOP,PD_CTRL_ACCEPT,PD_CTRL_DR_SWAP };
struct typec_altmode {int n;};
struct typec_altmode_desc {int svid;};
struct pd_mode_data {int altmodes;struct typec_altmode_desc altmode_desc[4];};
struct controller {
 int (*set_roles)(struct controller*,bool,enum typec_role,enum typec_data_role);
 int (*set_orientation)(struct controller*,enum typec_orientation);
};
struct tcpm_port {
 unsigned long host_role_deadline;
 int polarity,cc1,cc2,negotiated_rev,swap_status,swap_complete,bc12_deadline;
 enum tcpm_state state,enter_state;
 enum typec_role pwr_role;
 enum typec_data_role data_role;
 struct {int data;} typec_caps;
 struct {int sender_response_time;} timings;
 struct pd_mode_data mode_data,mode_data_prime;
 struct typec_altmode *partner_altmode[4],*plug_prime_altmode[4];
 struct controller *tcpc;
 void *partner,*role_sw,*typec_port;
 bool pd_capable,registered,attached,get_bc12_type,bc12_parked,bc12_pending;
 bool swap_pending,non_pd_role_swap,send_discover,send_discover_prime;
};
static int fault,ams,txerr,detach_tx,declared,bound,unbound,roles,requests,pdphy,entered,orient;
static struct typec_altmode alt[4];
static void tcpm_set_state(struct tcpm_port*p,enum tcpm_state s,int delay){p->state=s;}
static void tcpm_ams_finish(struct tcpm_port*p){++ams;}
static int tcpm_pd_send_control(struct tcpm_port*p,int t,int to){
 if(detach_tx)p->state=DETACHED;
 return txerr;
}
static void tcpm_aug_supply_req_complete(struct tcpm_port*p,int err){}
static int typec_set_orientation(void*t,enum typec_orientation o){orient=o;return fault==1?-ENODEV:0;}
static int usb_role_switch_set_role(void*t,enum usb_role u){requests++;roles=u;return fault==2?-EIO:0;}
static int typec_set_mode(void*t,int state){
 if(fault==3 || (fault==6 && entered))return -ETIMEDOUT;
 return 0;
}
static int set_roles(struct controller*c,bool a,enum typec_role r,enum typec_data_role d){
 pdphy++;return fault==4?-EPIPE:0;
}
static int set_orientation(struct controller*c,enum typec_orientation o){return fault==5?-EAGAIN:0;}
static void typec_set_data_role(void*t,enum typec_data_role d){declared++;}
static void typec_set_pwr_role(void*t,enum typec_role r){}
static struct controller controller={set_roles,set_orientation};
static struct typec_altmode *typec_partner_register_altmode(void*p,struct typec_altmode_desc*d){
 assert(bound<4);entered++;return &alt[bound++];}
static void typec_unregister_altmode(struct typec_altmode *d){if(d)unbound++;}
"""
body=r"""
static struct tcpm_port setup(int data,int power,int flip){
 fault=ams=txerr=detach_tx=declared=bound=unbound=roles=requests=pdphy=entered=orient=0;
 struct tcpm_port p={.polarity=flip,.data_role=data,.pwr_role=power,.registered=true,.attached=true,
 .pd_capable=true,.negotiated_rev=PD_REV30,.get_bc12_type=true,.tcpc=&controller,.partner=&controller,
 .role_sw=&controller,.typec_port=&controller,.state=DR_SWAP_ACCEPT,.typec_caps={TYPEC_PORT_DRD}};
 return p;
}
static void partner(struct tcpm_port*p){p->mode_data.altmodes=1;tcpm_register_partner_altmodes(p);}
int main(void){
 struct tcpm_port p=setup(TYPEC_DEVICE,TYPEC_SINK,1);
 fault=6;partner(&p);step(&p);assert(p.state==DR_SWAP_CHANGE_DR);step(&p);
 printf("discovery/DR_SWAP with old-mode-only timeout: probes=%d host_request=%d data=%d ready=%d\n",
     bound,roles==USB_ROLE_HOST,p.data_role,p.state==SNK_READY);
 if(OLD){assert(entered==1 && p.state==SNK_READY && p.data_role==TYPEC_DEVICE && roles==USB_ROLE_HOST && !pdphy);return 0;}
 assert(!entered && p.state==SNK_READY && p.data_role==TYPEC_HOST && roles==USB_ROLE_HOST && pdphy==1);
 assert(p.send_discover && !p.send_discover_prime);partner(&p);assert(bound==1);
 tcpm_unregister_altmodes(&p);tcpm_unregister_altmodes(&p);assert(unbound==1);
 int n=0;
 const int e[]={0,-ENODEV,-EIO,-ETIMEDOUT,-EPIPE,-EAGAIN};
 for(int a=0;a<=1;a++)for(int power=0;power<=1;power++)for(int rev=1;rev<=2;rev++)
 for(int data=0;data<=1;data++)for(int flip=0;flip<=1;flip++)for(int f=0;f<=5;f++){
  p=setup(data,power,flip);p.negotiated_rev=rev;fault=f;
  if(data || rev==2)partner(&p);
  assert(bound==data);
  if(a){
   p.swap_pending=true;p.state=DR_SWAP_SEND;step(&p);
   assert(p.state==DR_SWAP_SEND_TIMEOUT);p.state=DR_SWAP_CHANGE_DR; /* partner accepts */
  }else{step(&p);assert(p.state==DR_SWAP_CHANGE_DR);}
  step(&p);assert(unbound==bound && p.mode_data.altmodes==0 && p.pwr_role==power);
  assert(orient==1+flip);
  if(f){
   assert(p.state==ERROR_RECOVERY && !declared && !ams && p.data_role==data);
   assert(!p.send_discover && !p.send_discover_prime);
   assert(!p.swap_pending && p.swap_complete==a && (!a || p.swap_status==e[f]));
   if(f==3)assert(requests==1 && !pdphy);
   step(&p);assert(p.state==PORT_RESET && p.swap_complete==a && (!a || p.swap_status==e[f]));
  }else{
   assert(p.state==ready_state(&p) && ams==1 && p.data_role==!data && declared==1 && pdphy==1);
   assert(roles==(data?USB_ROLE_DEVICE:USB_ROLE_HOST));
   assert(p.send_discover==(!data || rev>PD_REV20));
   if(p.send_discover){int b=bound;partner(&p);assert(bound==b+!data);}
   tcpm_unregister_altmodes(&p);assert(unbound==bound);
  }
  n++;
 }
 printf("PASS %d DR swaps (5 failure sites + success, pending/peer, sink/source, PD2/3, both roles and orientations)\n",n);
 for(int d=0;d<=1;d++)for(int err=0;err<=1;err++){
  p=setup(0,0,0);detach_tx=d;txerr=err?-EIO:0;step(&p);
  assert(p.state==(d?DETACHED:err?ERROR_RECOVERY:DR_SWAP_CHANGE_DR));assert(!declared&&!requests);
 }
 p=setup(0,0,0);p.state=DR_SWAP_SEND_TIMEOUT;p.swap_pending=true;step(&p);
 assert(p.swap_status==-ETIMEDOUT&&p.swap_complete==1&&p.state==SNK_READY);
 p=setup(0,0,1);p.partner=NULL;partner(&p);assert(!bound);
 p=setup(0,0,0);p.state=SNK_ATTACHED;p.cc1=TYPEC_CC_RP_DEF;p.attached=false;p.pd_capable=false;
 assert(!tcpm_set_roles(&p,true,TYPEC_STATE_USB,TYPEC_SINK,TYPEC_DEVICE));
 assert(p.bc12_pending && p.bc12_parked && roles==USB_ROLE_NONE);
 p.attached=p.pd_capable=true;p.state=DR_SWAP_CHANGE_DR;step(&p);
 assert(!p.bc12_pending&&!p.bc12_parked&&roles==USB_ROLE_HOST);
 puts("PASS conditional Accept, detach while sending, timeout, null partner, BC1.2 pending to host, repeat unregister");
}
"""
def fragment(s,fn):
    matches=list(re.finditer('^static (?:int|void) '+fn+r'\([^;{]*\)\n\{',s,re.M))
    assert len(matches)==1,fn
    start=matches[0].start()
    return s[start:s.index('\n}',start)+2]+'\n'
def run(path,old):
    s=Path(path).read_text()
    block=s[s.index('static void run_state_machine(struct tcpm_port *port)\n{'):]
    cases=block[block.index('\tcase DR_SWAP_SEND:'):block.index('\tcase FR_SWAP_SEND:')]
    cases+=block[block.index('\tcase ERROR_RECOVERY:'):block.index('\tcase PORT_RESET:')]
    functions=''.join(fragment(s,f) for f in ('tcpm_set_state_cond','tcpm_mux_set','tcpm_set_roles','tcpm_register_partner_altmodes','tcpm_unregister_altmodes','tcpm_swap_complete'))
    unit=preamble+functions+"""
static void step(struct tcpm_port*port){
 int ret __attribute__((unused));
 port->enter_state=port->state;
 switch(port->state){
"""+cases+"""
 default:assert(0);
 }
}
"""+body
    with tempfile.TemporaryDirectory() as d:
        c=Path(d)/'state.c';c.write_text(unit)
        exe=Path(d)/'state'
        subprocess.run(['cc','-std=gnu11','-O2','-Wall','-Werror',f'-DOLD={old}',str(c),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
run(sys.argv[1],1)
run(sys.argv[2],0)
