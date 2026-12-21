"""Extract stream and notification branches, stub hardware; no device commands."""
from pathlib import Path
s=Path('dp_ctrl.c').read_text()
d=Path('dp_display.c').read_text()
def block(s,a,b):
 i=s.index(a)
 return s[i:s.index(b,i)]
c=r'''
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#define DRM_ERROR(...) ((void)0)
#define drm_dbg_dp(...) ((void)0)
#define DP_PHY_DPRX 0
#define ST_DISPLAY_OFF 10
#define ST_CONNECTED 20
struct ctrl {bool stream_clks_on;int pixel_clk;};
struct display {int hpd_state;};
static int fault,link,phy,opp,pix,puts_pm,notice,exit_phy,shutdowns;
static int acquire(void) {
 if(fault==1)return -1;
 assert(!link&&!phy&&!opp);
 link=phy=opp=1;return 0;
}
#define msm_dp_ctrl_enable_mainlink_clocks(...) acquire()
#define clk_set_rate(...) (fault==2?-2:0)
#define clk_prepare_enable(...) (fault==3?-3:(++pix,0))
#define msm_dp_ctrl_channel_eq_ok(...) false
#define msm_dp_ctrl_link_retrain(...) (fault==4?-4:0)
#define msm_dp_ctrl_clear_training_pattern(...) ((void)0)
#define msm_dp_ctrl_wait4video_ready(...) (fault==5?-5:0)
#define msm_dp_ctrl_mainlink_ready(...) true
#define dev_pm_opp_set_rate(a,b) (opp=b)
static void msm_dp_ctrl_off(struct ctrl *ctrl) {
 assert(link==1&&phy==1);link--;phy--;shutdowns++;
 if(ctrl->stream_clks_on){assert(pix==1);pix--;ctrl->stream_clks_on=false;}
}
static int stream(struct ctrl *ctrl,bool force_link_train){
 int ret=0;bool mainlink_ready;struct ctrl *msm_dp_ctrl=ctrl;
'''
x=block(s,'int msm_dp_ctrl_on_stream(', 'void msm_dp_ctrl_off_link_stream(')
c+=block(x,'if (!ctrl->link_clks_on)', 'reinit_completion(&ctrl->video_comp)').replace('ctrl->link_clks_on','link')
c+=x[x.index('ret = msm_dp_ctrl_wait4video_ready(ctrl);'):]
c+=r'''
#define msm_dp_display_enable(x,y) stream(ctrl,force_link_train)
#define msm_dp_display_host_phy_exit(x) (++exit_phy)
#define msm_dp_display_post_enable(x) (++notice,0)
#define msm_dp_display_disable(x) assert(0)
static void bridge(struct display *msm_dp_display,struct ctrl *ctrl) {
 bool force_link_train=true;int rc;
'''
c+=block(d,'rc = msm_dp_display_enable(msm_dp_display, force_link_train);','out_unlock:').replace('pm_runtime_put_sync(&dp->pdev->dev);','++puts_pm;')
c+=r'''
out_unlock:return;
}
int main(void){
 for(int existing=0;existing<=1;existing++){
 for(int f=1;f<=5;f++){
  if(existing&&f==1)continue;
  struct display d={0};struct ctrl ctrl={0};
  shutdowns=notice=exit_phy=0;link=phy=opp=existing;fault=f;
  bridge(&d,&ctrl);
  assert(d.hpd_state==ST_DISPLAY_OFF&&notice==0&&exit_phy==1);
  assert(!link&&!phy&&!opp&&!pix&&!ctrl.stream_clks_on);
  assert(shutdowns==(f!=1));
  fault=0;bridge(&d,&ctrl);assert(notice==1&&d.hpd_state==ST_CONNECTED);
  assert(link==1&&phy==1&&opp==1&&pix==1);
  msm_dp_ctrl_off(&ctrl);opp=0;assert(!link&&!phy&&!pix);
 }}
 puts("PASS 9 early/late failures, existing/new link, no false connection, successful retry + single disable");
}
'''
Path('dp-path.c').write_text(c)
