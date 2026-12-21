// SPDX-License-Identifier: GPL-2.0-only
static void topology_test(void) {
    struct dpu_lm_cfg cfg[6];
    struct dpu_hw_mixer lm[6];
    struct dpu_rm rm={0};
    struct dpu_global_state g={0};
    struct msm_display_topology dual={2,2}, plain={2,0};
    for(int i=0;i<6;i++) {
        cfg[i]=(struct dpu_lm_cfg){LM_0+i, LM_0+(i^1), PINGPONG_0+i,i<4?DSPP_0+i:0};
        lm[i].cap=&cfg[i];
        rm.mixer_blks[i]=lm+i;
    }
    assert(!_dpu_rm_reserve_lms(&rm,&g,41,&dual));
    assert(!_dpu_rm_reserve_lms(&rm,&g,42,&plain));
    assert(_dpu_rm_reserve_lms(&rm,&g,43,&dual)==-ENAVAIL);
    assert(!_dpu_rm_reserve_lms(&rm,&g,43,&plain));
    for(int i=0;i<6;i++){
        assert(g.mixer_to_crtc_id[i]==41u+i/2);
        assert(g.pingpong_to_crtc_id[i]==41u+i/2);
        if(i<4)assert(g.dspp_to_crtc_id[i]==41u+i/2);
    }
    puts("PASS two DSPP pairs and bare LM4/5, no cross-CRTC reservation loss");
}
static void verify_writes(struct io *io,const struct drm_color_lut *lut) {
    assert(io->n==1541);
    for(int c=0;c<3;c++)assert(io->off[c]==0x17c8u+8*c && !io->val[c]);
    for(int i=0;i<1024;i++) {
        const u32 data[]={lut[i].green,lut[i].blue,lut[i].red};
        for(int ch=0;ch<3;ch++){
            unsigned idx=3+(i/2)*3+ch;
            assert(io->off[idx]==0x17c4u+8*ch);
            u32 code=(io->val[idx]>>(16*(i%2)))&65535;
            assert(code==(data[ch]*1023+32767)/65535);
        }
    }
    assert(io->off[1539]==0x17dc && io->val[1539]==1);
    assert(io->off[1540]==0x17c0 && io->val[1540]==1);
}
static void sequence(int split){
    struct dpu_crtc_state state={.num_mixers=2};
    struct drm_crtc crtc={.state=&state.base};
    struct drm_crtc_state old={0};
    struct drm_atomic_state atomic={&old};
    struct sblk s={.gc={.base=0x17c0}};
    struct cap cap={.sblk=&s};
    struct dpu_hw_dspp ds[2]={0};
    struct dpu_hw_ctl ctl[2]={0};
    for(unsigned i=0;i<2;i++){
        ds[i].idx=DSPP_0+i;ds[i].cap=&cap;
        ds[i].ops.setup_pcc=pcc;
        ds[i].ops.setup_gc=dpu_setup_dspp_gc;
        ctl[i].ops.update_pending_flush_dspp=dpu_hw_ctl_update_pending_flush_dspp;
        state.mixers[i].lm_ctl=ctl+(split?i:0);
        state.mixers[i].hw_dspp=ds+i;
    }
    struct drm_color_lut table[1024];
    for(int i=0;i<1024;i++){
        table[i]=(struct drm_color_lut){(u16)(i*65535/1023),(u16)(65535-i*65535/1023),(u16)((i*7499)^0xabcd),0};
    }
    struct drm_property_blob lut={sizeof(table),table},ctm={0};
    assert(!validate(&state.base));
    state.base.gamma_lut=&lut;
    assert(!validate(&state.base));
    for(int n=0;n<=2048;n++)if(n!=1024){
        lut.length=n*sizeof(*table);
        assert(validate(&state.base)==-EINVAL);
    }
    lut.length=sizeof(table);
    state.base.ctm=&ctm;
    state.base.color_mgmt_changed=true;
    _dpu_crtc_setup_cp_blocks(&crtc,&atomic);
    assert(ctl[0].pending_flush_mask==(split?BIT(13):BIT(13)|BIT(14)));
    assert(ctl[1].pending_flush_mask==(split?BIT(14):0));
    for(int i=0;i<2;i++){
        verify_writes(&ds[i].hw,table);ds[i].hw.n=0;
        assert(ds[i].pcc==1);ctl[i].pending_flush_mask=0;
    }
    old=state.base;
    state.base.ctm=NULL;
    _dpu_crtc_setup_cp_blocks(&crtc,&atomic);
    assert(!ds[0].pcc&&!ds[1].pcc&&!ds[0].hw.n&&!ds[1].hw.n);
    old=state.base;
    state.base.gamma_lut=NULL;
    ctl[0].pending_flush_mask=ctl[1].pending_flush_mask=0;
    _dpu_crtc_setup_cp_blocks(&crtc,&atomic);
    assert(ctl[0].pending_flush_mask==(split?BIT(13):BIT(13)|BIT(14)));
    assert(ctl[1].pending_flush_mask==(split?BIT(14):0));
    for(int i=0;i<2;i++){
        assert(ds[i].hw.n==1 && ds[i].hw.off[0]==0x17c0 && ds[i].hw.val[0]==0);
        ds[i].hw.n=0;
    }
    old=state.base;
    state.base.gamma_lut=&lut;
    state.base.color_mgmt_changed=false;
    state.base.modeset=true;
    _dpu_crtc_setup_cp_blocks(&crtc,&atomic);
    for(int i=0;i<2;i++){verify_writes(&ds[i].hw,table);ds[i].hw.n=0;}
    state.base.modeset=false;
    _dpu_crtc_setup_cp_blocks(&crtc,&atomic);
    assert(!ds[0].hw.n&&!ds[1].hw.n);
    struct dpu_hw_ctl newer={0};
    dpu_hw_ctl_update_pending_flush_dspp_sub_blocks(&newer,DSPP_1,DPU_DSPP_GC);
    assert(newer.pending_flush_mask==BIT(29)&&newer.pending_dspp_flush_mask[1]==BIT(5));
    printf("PASS %d CTL, 2 DSPP: 2 x 1024 RGB, flush, CTM-only, disable, replay, idle, 2048 sizes rejected\n",split+1);
}
int main(void){
    topology_test();
    sequence(0);
    sequence(1);
    return 0;
}
