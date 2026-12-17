import json, sys
from pathlib import Path
src=Path(sys.argv[1]).read_bytes()
p=json.loads(Path(__file__).with_name('rear-profile.json').read_text())
r,b=p['wb']; a,c,d,e=p['q5_delta']
def sub(x,y):
 global src
 x=x.encode();y=y.encode()
 assert src.count(x)==1,x
 src=src.replace(x,y)
sub('static void chart_chroma_row','template<int A,int B,int C,int D>\nstatic void chart_chroma_row')
sub('vmulq_n_s16(u,34),v,-13','vmulq_n_s16(u,A),v,B')
sub('vmulq_n_s16(u,26),v,74','vmulq_n_s16(u,C),v,D')
sub('if (front) chart_chroma_row(rgb_out.data() + (size_t)y * out_w * 3, out_w);',f'if (front) chart_chroma_row<34,-13,26,74>(rgb_out.data() + (size_t)y * out_w * 3, out_w);\n        else chart_chroma_row<{a},{c},{d},{e}>(rgb_out.data() + (size_t)y * out_w * 3, out_w);')
sub('if (front && isp.frame_idx == 0) { isp.r_gain = 2.1064f; isp.b_gain = 1.8154f; }',f'if (isp.frame_idx == 0) {{ isp.r_gain = front ? 2.1064f : {r}f; isp.b_gain = front ? 1.8154f : {b}f; }}')
sub('float target_rg = std::clamp((float)(avg_g / avg_r), front ? 0.5f : 0.85f, front ? 5.0f : 2.60f);',f'const float target_rg = {r}f * 0.8f + 0.2f * std::clamp((float)(avg_g / avg_r), {r}f * 0.70f, {r}f * 1.30f);')
sub('float target_bg = std::clamp((float)(avg_g / avg_b), front ? 0.5f : 0.85f, front ? 5.0f : 2.60f);',f'const float target_bg = {b}f * 0.8f + 0.2f * std::clamp((float)(avg_g / avg_b), {b}f * 0.70f, {b}f * 1.30f);')
Path(sys.argv[2]).write_bytes(src)
