"""Host-only unit test. Extract the actual ACK functions, replace MMIO with an in-memory log."""
from pathlib import Path
import os,re,subprocess as sp,tempfile
src=Path(os.environ['KERNEL_SRC'])
path=src/'drivers/gpu/drm/msm/disp/dpu1'
def block(name,start,end):
    s=(path/name).read_text()
    a=s.index(start); return s[a:s.index(end,a)]
def function(rel,name):
    s=(path/rel).read_text()
    a=s.index(name+'(')
    return s[s.rfind('\n',0,a)+1:s.index('\n}',a)+2]+'\n'
def define(rel,key):
    return re.search(r'^#define\s+'+key+r'[ \t]+.*$',(path/rel).read_text(),re.M)[0]+'\n'
# Use the same drm helper implementation and compile the exact blob-length guard.
p=src/'include/drm/drm_color_mgmt.h'
lut=str(p)
guard=block('dpu_crtc.c','\tif (crtc_state->gamma_lut &&\n','\n\t/* don')
code=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stddef.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>
#include <errno.h>
#define BIT(x) (1u<<(x))
#define MAX_BLOCKS 8
#define DPU_DEBUG(...) ((void)0)
#define DPU_ERROR(...) ((void)0)
#define ARRAY_SIZE(a) ((int)(sizeof(a)/sizeof(a[0])))
#define trace_dpu_rm_reserve_lms(...) ((void)0)
#define LM_0 1
#define LM_MAX 7
#define PINGPONG_0 1
#define DPU_DSPP_PCC 1
#define DPU_DSPP_GC 2
#define DIV_ROUND_CLOSEST(n,d) (((n)+(d)/2)/(d))
#define DIV_ROUND_CLOSEST_ULL(n,d) DIV_ROUND_CLOSEST(n,d)
#define mul_u32_u32(a,b) ((uint64_t)(a)*(b))
typedef uint32_t u32;
typedef uint16_t u16;
enum dpu_dspp {DSPP_0=1,DSPP_1,DSPP_2,DSPP_3,DSPP_MAX};
struct dpu_lm_cfg {int id,lm_pair,pingpong,dspp;};
struct dpu_hw_mixer {struct dpu_lm_cfg *cap;};
struct dpu_rm {struct dpu_hw_mixer *mixer_blks[6]; int pingpong_blks[6],dspp_blks[4];};
struct dpu_global_state {u32 mixer_to_crtc_id[6],pingpong_to_crtc_id[6],dspp_to_crtc_id[4];};
struct msm_display_topology {int num_lm,num_dspp;};
#define to_dpu_hw_mixer(p) (p)
struct drm_color_lut {u16 red,green,blue,reserved;};
struct drm_property_blob {size_t length;void *data;};
struct drm_crtc_state {struct drm_property_blob *gamma_lut,*ctm;bool modeset,color_mgmt_changed;};
struct drm_crtc {struct drm_crtc_state *state;};
struct drm_atomic_state {struct drm_crtc_state *old;};
#define drm_atomic_get_old_crtc_state(a,c) ((a)->old)
#define drm_atomic_crtc_needs_modeset(s) ((s)->modeset)
struct dpu_hw_pcc_cfg {int set;};
static void _dpu_crtc_get_pcc_coeff(struct drm_crtc_state *s,struct dpu_hw_pcc_cfg *p){p->set=!!s->ctm;}
struct io {unsigned n; u32 off[1600],val[1600];};
static void log_write(struct io *io,u32 reg,u32 word){
 assert(io->n<1600);io->off[io->n]=reg;io->val[io->n++]=word;
}
#define DPU_REG_WRITE log_write
struct sblk {struct {u32 base;} gc;};
struct cap {struct sblk *sblk;};
struct dpu_hw_dspp {struct io hw;struct cap *cap;enum dpu_dspp idx; int pcc;
 struct {void (*setup_pcc)(struct dpu_hw_dspp*,struct dpu_hw_pcc_cfg*);void(*setup_gc)(struct dpu_hw_dspp*,const struct drm_color_lut*);} ops;};
struct dpu_hw_ctl {u32 pending_flush_mask,pending_dspp_flush_mask[4];struct { void(*update_pending_flush_dspp)(struct dpu_hw_ctl*,enum dpu_dspp,u32);} ops;};
struct dpu_crtc_state {struct drm_crtc_state base; int num_mixers;
 struct {struct dpu_hw_ctl *lm_ctl;struct dpu_hw_dspp *hw_dspp;} mixers[2];};
#define to_dpu_crtc_state(s) ((struct dpu_crtc_state *)(s))
static void pcc(struct dpu_hw_dspp *d,struct dpu_hw_pcc_cfg *cfg){d->pcc=cfg?cfg->set:0;}
'''
code+=define('dpu_hw_dspp.h','DPU_GAMMA_LUT_SIZE')+define('dpu_hw_ctl.c','DSPP_IDX')
code+=function(lut,'drm_color_lut_extract')+function(lut,'drm_color_lut_size')
code+=block('dpu_hw_dspp.c','/* DSPP GC v1.8 */','static void dpu_setup_dspp_pcc(')
for name in ['reserved_by_other','_dpu_rm_get_lm_peer','_dpu_rm_check_lm_and_get_connected_blks','_dpu_rm_reserve_lms']:
    code+=function('dpu_rm.c',name)
for name in ['dpu_hw_ctl_update_pending_flush_dspp','dpu_hw_ctl_update_pending_flush_dspp_sub_blocks']:
    code+=function('dpu_hw_ctl.c',name)
code+=function('dpu_crtc.c','_dpu_crtc_setup_cp_blocks')
code+='static int validate(struct drm_crtc_state *crtc_state){\n'+guard+'\nreturn 0;\n}\n'
code+=(Path(__file__).with_name('mocktest.c')).read_text()
with tempfile.TemporaryDirectory() as t:
    f=Path(t)/'test.c'
    f.write_text(code)
    builds=[('gcc',['-O1','-fsanitize=undefined,address','-fno-sanitize-recover=all'])] if os.getenv('ASAN') else [('clang',['-O2']),('gcc',['-O1','-fsanitize=undefined','-fno-sanitize-recover=all'])]
    for cc,flags in builds:
        exe=Path(t)/cc
        sp.run([cc,'-std=gnu11','-Wall','-Werror','-Wno-unused-parameter',*flags,str(f),'-o',str(exe)],check=True)
        print(cc,' '.join(flags),flush=True)
        sp.run([str(exe)],check=True)
