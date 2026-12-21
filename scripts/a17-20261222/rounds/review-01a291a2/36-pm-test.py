from pathlib import Path
s=Path('dp_display.c').read_text()
def fn(name,start):
 i=s.index(start,s.index(name))
 return s[i:s.index('\n}',i)+3]
c=r'''
#include <assert.h>
#include <stdio.h>
#include <stdbool.h>
enum {ST_DISPLAY_OFF,ST_MAINLINK_READY,ST_CONNECTED,ST_DISCONNECT_PENDING,ST_DISCONNECTED};
struct dev {int hpd_state;bool power_on,internal_hpd,core_initialized;};
static int refs,fail,lock,io,signals;
#define mutex_lock(x) assert(lock++==0)
#define mutex_unlock(x) assert(--lock==0)
#define pm_runtime_resume_and_get(x) (fail==1?-1:(++refs,0))
#define pm_runtime_put_sync(x) assert(--refs>=0)
#define msm_dp_display_set_mode(...) (fail==2?-2:0)
#define msm_dp_display_host_phy_init(x) ((void)0)
#define msm_dp_display_host_phy_exit(x) ((void)0)
#define msm_dp_display_enable(x,y) (fail==3?-3:(dp->power_on=true,0))
#define msm_dp_display_post_enable(x) (fail==4?-4:(++signals,0))
#define msm_dp_display_disable(x) do{assert(dp->power_on);dp->power_on=false;}while(0)
#define drm_dbg_dp(...) ((void)0)
#define DRM_ERROR(...) ((void)0)
#define msm_dp_aux_hpd_intr_disable(x) (--io)
#define msm_dp_aux_hpd_disable(x) (--io)
#define msm_dp_aux_hpd_enable(x) (++io)
#define msm_dp_aux_hpd_intr_enable(x) (++io)
#define msm_dp_ctrl_core_clk_enable(x) (fail?-9:0)
#define msm_dp_ctrl_reset(x) (++io)
#define msm_dp_ctrl_enable_irq(x) (++io)
#define msm_dp_aux_init(x) (++io)
'''
c+='static int host(struct dev *dp) {\n'+fn('static int msm_dp_display_host_init(', 'int ret;')
for orig,name in [('atomic_enable','up'),('atomic_post_disable','down'),('hpd_enable','hpd'),('hpd_disable','unhpd')]:
 c+='static void '+name+'(struct dev *dp){struct dev *msm_dp_display=dp;int hpd_state,rc;bool force_link_train=false;\n'+fn('void msm_dp_bridge_'+orig+'(', 'mutex_lock(')
c+=r'''
int main(void) {
 struct dev d={0};fail=1;
 assert(host(&d)==-9&&!d.core_initialized&&!io);
 hpd(&d);unhpd(&d);assert(!refs&&!io&&!lock);
 fail=0;assert(host(&d)==0&&d.core_initialized&&io==3);io=0;
 hpd(&d);hpd(&d);assert(refs==1&&io==2);
 for(int state=0;state<=4;state++)for(fail=0;fail<=4;fail++){
   d.hpd_state=state;signals=0;up(&d);
   int ok=fail==0&&state<2;
   assert(!lock&&signals==ok&&refs==1+ok&&d.power_on==ok);
   if(ok){up(&d);assert(refs==2&&signals==1);}
   if(fail==3)d.hpd_state=ST_DISCONNECTED;
   down(&d);down(&d);
   assert(!d.power_on&&!lock&&refs==1);
   if(fail==3)assert(d.hpd_state==ST_DISCONNECTED);
 }
 unhpd(&d);unhpd(&d);assert(!refs&&!io&&!lock);
 puts("PASS 25 bridge state/fault combinations, double close, HPD ownership and core clock failure");
}
'''
Path('pm.c').write_text(c)
