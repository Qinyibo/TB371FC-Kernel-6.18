from pathlib import Path
import difflib,hashlib,json,subprocess as sp,shutil
root=Path(__file__).resolve().parent
D=Path('drivers/gpu/drm/msm/disp/dpu1')
src={q.relative_to(root/'base').as_posix():q.read_text() for q in (root/'base').rglob('*') if q.is_file()}
orig=src.copy()
def change(name,old,new,count=1):
    key=(D/name).as_posix()
    assert src[key].count(old)==count,(name,old,src[key].count(old))
    src[key]=src[key].replace(old,new)
def patch(name,before):
    p=[]
    for n in sorted(src):
        p.extend(difflib.unified_diff(before[n].splitlines(True),src[n].splitlines(True),'a/'+n,'b/'+n))
    path=root/(name+'.patch')
    path.write_text(''.join(p),encoding='utf8',newline='\n')
    print(name,len(p),hashlib.sha256(path.read_bytes()).hexdigest())
    return src.copy()
rm='dpu_rm.c'
crtc='dpu_crtc.c'
change(rm,'''	if (!topology->num_dspp)
		return true;
''','''	/* A DSPP is wired to its mixer. Keep it through color-only commits,
	 * including the commit which disables the last color block.
	 */
	if (!lm_cfg->dspp) {
		*dspp_idx = -1;
		return !topology->num_dspp;
	}
''')
change(rm,'	int dspp_idx[MAX_BLOCKS] = {0};','	int dspp_idx[MAX_BLOCKS];')
change(rm,'''		global_state->dspp_to_crtc_id[dspp_idx[i]] =
			topology->num_dspp ? crtc_id : 0;''','''		if (dspp_idx[i] >= 0)
			global_state->dspp_to_crtc_id[dspp_idx[i]] = crtc_id;''')
change(crtc,'''	dpu_rm_release(global_state, crtc);

	if (!crtc_state->enable)''','''	dpu_rm_release(global_state, crtc);

	cstate = to_dpu_crtc_state(crtc_state);
	cstate->num_mixers = 0;
	memset(cstate->mixers, 0, sizeof(cstate->mixers));

	if (!crtc_state->enable)''')
change(crtc,'''	cstate = to_dpu_crtc_state(crtc_state);

	num_ctl =''','''	num_ctl =''')
owner=patch('0001-dpu-mixer-dspp',orig)
change('dpu_hw_catalog.h',' * @DPU_DSPP_PCC             Panel color correction block',' * @DPU_DSPP_PCC             Panel color correction block\n * @DPU_DSPP_GC              Gamma correction block')
change('dpu_hw_catalog.h','	DPU_DSPP_PCC = 0x1,','	DPU_DSPP_PCC = 0x1,\n	DPU_DSPP_GC,')
change('dpu_hw_catalog.h',''' * @pcc: pixel color correction block
 */
struct dpu_dspp_sub_blks {
	struct dpu_pp_blk pcc;
};''',''' * @pcc: pixel color correction block
 * @gc: gamma correction block
 */
struct dpu_dspp_sub_blks {
	struct dpu_pp_blk pcc;
	struct dpu_pp_blk gc;
};''')
change('catalog/dpu_6_0_sm8250.h','static const struct dpu_dspp_cfg sm8250_dspp[] = {','''static const struct dpu_dspp_sub_blks sm8250_dspp_sblk = {
	.pcc = {.name = "pcc", .base = 0x1700,
		.len = 0x90, .version = 0x40000},
	.gc = {.name = "gc", .base = 0x17c0,
		.len = 0x40, .version = 0x10008},
};

static const struct dpu_dspp_cfg sm8250_dspp[] = {''')
change('catalog/dpu_6_0_sm8250.h','&sdm845_dspp_sblk,','&sm8250_dspp_sblk,',4)
change('dpu_hw_dspp.h','struct dpu_hw_dspp;','''struct dpu_hw_dspp;
struct drm_color_lut;

#define DPU_GAMMA_LUT_SIZE 1024''')
change('dpu_hw_dspp.h','''	void (*setup_pcc)(struct dpu_hw_dspp *ctx, struct dpu_hw_pcc_cfg *cfg);

};''','''	void (*setup_pcc)(struct dpu_hw_dspp *ctx, struct dpu_hw_pcc_cfg *cfg);

	/** @setup_gc: Program the gamma LUT, or disable GC if @lut is NULL. */
	void (*setup_gc)(struct dpu_hw_dspp *ctx, const struct drm_color_lut *lut);
};''')
dspp='dpu_hw_dspp.c'
change(dspp,'#include <drm/drm_managed.h>','#include <drm/drm_color_mgmt.h>\n#include <drm/drm_managed.h>')
change(dspp,'static void dpu_setup_dspp_pcc(','''/* DSPP GC v1.8 */
#define GC_EN BIT(0)
#define GC_DATA(c) (0x04 + (c) * 8)
#define GC_INDEX(c) (0x08 + (c) * 8)
#define GC_LUT_SWAP 0x1c

static u32 gc_pair(u16 even, u16 odd)
{
	return drm_color_lut_extract(even, 10) |
	       drm_color_lut_extract(odd, 10) << 16;
}

static void dpu_setup_dspp_gc(struct dpu_hw_dspp *ctx,
			      const struct drm_color_lut *lut)
{
	u32 base = ctx->cap->sblk->gc.base;
	unsigned int i;

	if (!lut) {
		DPU_REG_WRITE(&ctx->hw, base, 0);
		return;
	}

	for (i = 0; i < 3; i++)
		DPU_REG_WRITE(&ctx->hw, base + GC_INDEX(i), 0);

	/* C0, C1 and C2 are green, blue and red respectively. */
	for (i = 0; i < DPU_GAMMA_LUT_SIZE; i += 2) {
		DPU_REG_WRITE(&ctx->hw, base + GC_DATA(0),
			      gc_pair(lut[i].green, lut[i + 1].green));
		DPU_REG_WRITE(&ctx->hw, base + GC_DATA(1),
			      gc_pair(lut[i].blue, lut[i + 1].blue));
		DPU_REG_WRITE(&ctx->hw, base + GC_DATA(2),
			      gc_pair(lut[i].red, lut[i + 1].red));
	}

	DPU_REG_WRITE(&ctx->hw, base + GC_LUT_SWAP, BIT(0));
	DPU_REG_WRITE(&ctx->hw, base, GC_EN);
}

static void dpu_setup_dspp_pcc(''')
change(dspp,'		c->ops.setup_pcc = dpu_setup_dspp_pcc;','''		c->ops.setup_pcc = dpu_setup_dspp_pcc;
	if (cfg->sblk->gc.base)
		c->ops.setup_gc = dpu_setup_dspp_gc;''')
change('dpu_hw_ctl.c','''		ctx->pending_dspp_flush_mask[dspp - DSPP_0] |= BIT(4);
		break;''','''		ctx->pending_dspp_flush_mask[dspp - DSPP_0] |= BIT(4);
		break;
	case DPU_DSPP_GC:
		ctx->pending_dspp_flush_mask[dspp - DSPP_0] |= BIT(5);
		break;''')
change(crtc,'#include <drm/drm_crtc.h>','#include <drm/drm_color_mgmt.h>\n#include <drm/drm_crtc.h>')
data=src[(D/crtc).as_posix()]
start=data.index('static void _dpu_crtc_setup_cp_blocks(')
end=data.index('static void dpu_crtc_atomic_begin(',start)
change(crtc,data[start:end],'''static void _dpu_crtc_setup_cp_blocks(struct drm_crtc *crtc,
				      struct drm_atomic_state *atomic)
{
	const struct drm_crtc_state *old = drm_atomic_get_old_crtc_state(atomic, crtc);
	struct drm_crtc_state *state = crtc->state;
	struct dpu_crtc_state *cstate = to_dpu_crtc_state(state);
	struct dpu_hw_pcc_cfg cfg;
	bool modeset = drm_atomic_crtc_needs_modeset(state);
	int i;

	if (!state->color_mgmt_changed && !modeset)
		return;

	if (state->ctm && (modeset || state->ctm != old->ctm))
		_dpu_crtc_get_pcc_coeff(state, &cfg);

	for (i = 0; i < cstate->num_mixers; i++) {
		struct dpu_hw_ctl *ctl = cstate->mixers[i].lm_ctl;
		struct dpu_hw_dspp *dspp = cstate->mixers[i].hw_dspp;

		if (!dspp)
			continue;

		if (dspp->ops.setup_pcc && (modeset || state->ctm != old->ctm)) {
			dspp->ops.setup_pcc(dspp, state->ctm ? &cfg : NULL);
			ctl->ops.update_pending_flush_dspp(ctl, dspp->idx, DPU_DSPP_PCC);
		}

		if (dspp->ops.setup_gc && (modeset || state->gamma_lut != old->gamma_lut)) {
			dspp->ops.setup_gc(dspp, state->gamma_lut ? state->gamma_lut->data : NULL);
			ctl->ops.update_pending_flush_dspp(ctl, dspp->idx, DPU_DSPP_GC);
		}
	}
}

''')
change(crtc,'	_dpu_crtc_setup_cp_blocks(crtc);','	_dpu_crtc_setup_cp_blocks(crtc, state);')
change(crtc,'if ctm is requested','if CTM or gamma is requested')
change(crtc,'	if (crtc_state->ctm)\n		topology.num_dspp','	if (crtc_state->ctm || crtc_state->gamma_lut)\n		topology.num_dspp')
change(crtc,'''	if ((clone_mode_requested && !clone_mode_enabled) ||''','''	/* A mixer without a DSPP must be replaced before enabling gamma. */
	if (new_crtc_state->enable && new_crtc_state->gamma_lut &&
	    !to_dpu_crtc_state(old_crtc_state)->mixers[0].hw_dspp)
		new_crtc_state->mode_changed = true;

	if ((clone_mode_requested && !clone_mode_enabled) ||''')
change(crtc,"	/* don't reallocate resources if only ACTIVE has beeen changed */",'''	if (crtc_state->gamma_lut &&
	    drm_color_lut_size(crtc_state->gamma_lut) != DPU_GAMMA_LUT_SIZE)
		return -EINVAL;

	/* don't reallocate resources if only ACTIVE has beeen changed */''')
change(crtc,'''	if (dpu_kms->catalog->dspp_count)
		drm_crtc_enable_color_mgmt(crtc, 0, true, 0);''','''	if (dpu_kms->catalog->dspp_count) {
		const struct dpu_dspp_sub_blks *sblk = dpu_kms->catalog->dspp[0].sblk;

		drm_crtc_enable_color_mgmt(crtc, 0, true,
					   sblk->gc.base ? DPU_GAMMA_LUT_SIZE : 0);
	}''')
patch('0002-dpu-sm8250-gamma',owner)
patch('gc-all',orig)
for name,table in [('base',orig),('owner',owner),('gc',src)]:
    manifest=[]
    for path,text in sorted(table.items()):
        p=root/name/path
        if name!='base':
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(text,newline='\n')
        assert p.read_bytes()==text.encode()
        manifest.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+path)
    (root/(name+'.sha256')).write_text('\n'.join(manifest)+'\n',newline='\n')
