import argparse, json, statistics as s, math
from pathlib import Path
base=Path(__file__).resolve().parent
ref=json.loads((base.parent/'hi1339-rawcal'/'measurements.json').read_text())['nominal_rgb']
p=json.loads((base/'rear-patches.json').read_text())
assert len(p)==24 and not any(a['clips'] for a in p)
rgb=[[v-64 for v in a['raw']] for a in p]
neutral=rgb[18:22]
r,b=(s.median(a[1]/a[c] for a in neutral) for c in [0,2])
def uv(a):
 l=sum(v*w for v,w in zip(a,[.2126,.7152,.0722]))
 return [(a[0]-l)/l,(a[2]-l)/l]
def gamma(v):
 v=max(0,min(1,v/959))
 return 12.92*v if v<=.0031308 else 1.055*v**(1/2.2)-.055
X=[uv([gamma(a[0]*r),gamma(a[1]),gamma(a[2]*b)]) for a in rgb[:18]]
Y=[uv(a) for a in ref[:18]]
def fit(ids,w):
 aa=.04+sum(X[i][0]**2 for i in ids)
 bb=.04+sum(X[i][1]**2 for i in ids)
 ab=sum(X[i][0]*X[i][1] for i in ids)
 d=aa*bb-ab*ab
 out=[]
 for k in range(2):
  au=sum(X[i][0]*(Y[i][k]-X[i][k]) for i in ids)
  bu=sum(X[i][1]*(Y[i][k]-X[i][k]) for i in ids)
  out.extend(round(max(-1.2,min(1.75,v))*32) for v in [w*(au*bb-bu*ab)/d,w*(bu*aa-au*ab)/d])
 return out
def score(w):
 e=[]
 for i in range(18):
  a=fit([j for j in range(18) if j!=i],w)
  u,v=X[i]; uu,vv=Y[i]
  e.append((u+(a[0]*u+a[1]*v)/32-uu)**2+(v+(a[2]*u+a[3]*v)/32-vv)**2)
 return math.sqrt(s.mean(e))
w=.7
out=dict(sensor='s5k4h7',packing='GRBG RAW10',black=64,white=1023,neutral_regions=4,wb=[round(r,4),round(b,4)],q5_delta=fit(list(range(18)),w),loo_rmse_before=score(0),loo_rmse_after=score(w),nominal_rgb=ref)
print(json.dumps(out,ensure_ascii=False))
assert out['loo_rmse_after'] < .95*out['loo_rmse_before']
reference = json.loads((base / 'rear-profile.json').read_text())
assert (out['wb'], out['q5_delta']) == (reference['wb'], reference['q5_delta'])
parser=argparse.ArgumentParser(description='Recompute the rear camera color profile')
parser.add_argument('--output',type=Path,help='Optional copy of the recomputed profile')
args=parser.parse_args()
if args.output is not None:
 args.output.write_text(json.dumps(out,indent=2)+'\n')
