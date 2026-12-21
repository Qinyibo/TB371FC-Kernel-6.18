"""Run the actual encoder choice and ping-pong writer against a memory log."""
from pathlib import Path
import os,subprocess as sp,tempfile
ack=Path(os.environ['KERNEL_SRC'])/'drivers/gpu/drm/msm/disp/dpu1'
ctrl=(ack/'dpu_encoder.c').read_text()
test=Path(os.environ['DITHER_C']).read_text()
def func(text,name):
    a=text.index('static void '+name+'(')
    return text[a:text.index('\n}',a)+2]+'\n'
s=(ack/'dpu_hw_pingpong.c').read_text()
h=(ack/'dpu_hw_pingpong.h').read_text()
code=r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
typedef uint32_t u32;
typedef uint64_t u64;
#define REG_MASK(n) ((1u<<(n))-1)
#define DITHER_MATRIX_SZ 16
struct dpu_hw_blk_reg_map {unsigned n;u32 at[8],value[8];};
struct sub {struct {u32 base;} dither;};
struct cap {struct sub *sblk;};
static void DPU_REG_WRITE(struct dpu_hw_blk_reg_map *r,u32 a,u32 d) {
    assert(r->n<8);r->at[r->n]=a; r->value[r->n++]=d;
}
'''
code+=h[h.index('struct dpu_hw_dither_cfg {'):h.index('};',h.index('struct dpu_hw_dither_cfg {'))+2]+'\n'
code+='''struct dpu_hw_pingpong {
  struct dpu_hw_blk_reg_map hw;
  struct cap *caps;
  struct { void (*setup_dither)(struct dpu_hw_pingpong*,struct dpu_hw_dither_cfg*); }ops;
};\n'''
code+=s[s.index('#define PP_DITHER_EN'):s.index('static int dpu_hw_pp_enable_te')]
i=ctrl.index('static u32 dither_matrix[')
code+=ctrl[i:ctrl.index('};',i)+2]+'\n'
code+=func(ctrl,'_dpu_encoder_setup_dither').replace('_dpu_encoder_setup_dither','control')
code+=func(test,'_dpu_encoder_setup_dither')
code+=r'''
int main(void) {
  struct sub s={.dither={.base=0x30e0}};
  struct cap cap={&s};
  struct dpu_hw_pingpong a={.caps=&cap,.ops={dpu_hw_pp_setup_dither}}, b=a;
  for(int d=0;d<=16;d++){
    a.hw.n=b.hw.n=0;
    control(&a,d);_dpu_encoder_setup_dither(&b,d);
    if(d!=8){
      assert(a.hw.n==b.hw.n);
      for(unsigned i=0;i<a.hw.n;i++)assert(a.hw.at[i]==b.hw.at[i]&&a.hw.value[i]==b.hw.value[i]);
    }else{
      assert(a.hw.n==1&&a.hw.value[0]==0);
      assert(b.hw.n==6&&b.hw.at[0]==0x30e4&&b.hw.value[0]==0xaa);
      for(unsigned i=0;i<16;i++){
        assert(b.hw.at[1+i/4]==0x30e8+(i/4)*4);
        assert(((b.hw.value[1+i/4]>>(4*(i%4)))&15)==dither_matrix[i]);
      }
      assert(b.hw.at[5]==0x30e0 && b.hw.value[5]==1);
      b.hw.n=0; b.ops.setup_dither(&b,NULL);
      assert(b.hw.n==1&&b.hw.at[0]==0x30e0&&b.hw.value[0]==0);
    }
  }
  b.ops.setup_dither=NULL;b.hw.n=0;
  _dpu_encoder_setup_dither(&b,8);assert(!b.hw.n);
  puts("PASS 8bpc=0xaa temporal=0 matrix=16/16 enable=1 teardown=0; 16 other inputs unchanged; no-op on missing block");
}
'''
with tempfile.TemporaryDirectory() as t:
    f=Path(t)/'d.c'
    f.write_text(code)
    for cc in ('clang','gcc'):
        exe=Path(t)/cc
        sp.run([cc,'-O2','-Wall','-Werror',str(f),'-o',str(exe)],check=True)
        sp.run([str(exe)],check=True)
