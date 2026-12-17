from pathlib import Path
import sys


path = Path(sys.argv[1]) / 'drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.c'
old = '''\t\ttiming->width = timing->width * drm_dsc_get_bpp_int(dsc) /
\t\t\t\t(dsc->bits_per_component * 3);
'''
new = '''\t\t/* Match the number of compressed pixel clocks sent by DSI. */
\t\ttiming->width = DIV_ROUND_UP(timing->width * drm_dsc_get_bpp_int(dsc),
\t\t\t\t\t     dsc->bits_per_component * 3);
'''
data = path.read_text()
assert data.count(old) == 1
path.write_text(data.replace(old, new))
