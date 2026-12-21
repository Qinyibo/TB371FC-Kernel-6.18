"""python dp36.py /path/to/36-hdmi. Compile dp.c with gcc -std=gnu11."""
from pathlib import Path
import sys,hashlib
d=Path(sys.argv[1])
s=(d/'dp_ctrl.c.v2.candidate').read_text()
def seg(a,b):
 i=s.index(a)
 return s[i:s.index(b,i)]
c=r'''
#include <stdbool.h>
#include <stdio.h>
#include <assert.h>
#define DRM_ERROR(...) ((void)0)
#define drm_dbg_dp(...) ((void)0)
#define DP_PHY_DPRX 0
struct C {bool stream_clks_on;int pixel_clk;};
static int fail,power,opp,links,pixel;
#define phy_configure(...) (fail==1?-1:0)
#define phy_power_on(...) (fail==2?-2:(++power,0))
#define phy_power_off(...) (--power)
#define dev_pm_opp_set_rate(dev,hz) ((hz)&&fail==3?-3:(opp=!!(hz),0))
#define msm_dp_ctrl_link_clk_enable(...) (fail==4?-4:(++links,0))
#define msm_dp_ctrl_link_clk_disable(...) (--links)
#define msm_dp_ctrl_link_retrain(...) (fail==5?-5:0)
#define msm_dp_ctrl_clear_training_pattern(...) ((void)0)
#define msm_dp_ctrl_channel_eq_ok(...) false
#define clk_disable_unprepare(...) (--pixel)
static int up(struct C *ctrl){int ret,force_link_train=1;
'''
c+=seg('ret = phy_configure(phy, &ctrl->phy_opts);','\n}\n\nstatic void msm_dp_ctrl_enable_sdp').replace('ctrl->link->link_params.rate * 1000','1000')
c+='\n}\nstatic int train(struct C *ctrl){int ret=0,force_link_train=1;\n'
c+=seg('if (force_link_train || !msm_dp_ctrl_channel_eq_ok(ctrl))','/* stop txing train pattern')
c+='\nend:return ret;}\nstatic void off(struct C *ctrl){\n'
off=seg('void msm_dp_ctrl_off_link_stream(','/* aux channel down')
c+=off[off.index('if (ctrl->stream_clks_on)'):]
c+=r'''
}
int main(void){
 struct C x={0};
 for(fail=1;fail<=4;fail++){
  assert(up(&x)==-fail);assert(!links&&!opp&&!power);
  off(&x);printf("hypothetical off_link_stream after fail %d: links=%d power=%d\n",fail,links,power);
  power=links=0;
 }
 for(fail=5;fail<=6;fail++){
  assert(!up(&x));pixel=1;x.stream_clks_on=true;
  assert(train(&x)==(fail==5?-5:0));
  assert(pixel==(fail==5?0:1)&&power==1&&links==1);
  off(&x);assert(!power&&!opp&&!pixel&&!links);
 }
 puts("PASS four local unwinds; retrain failure/success followed by one stream off");
 return 0;
}
'''
Path('dp.c').write_text(c)
