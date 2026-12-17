import json,statistics as s,math
from pathlib import Path
import sys
d=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('measurements.json')).read_text())
def uv(rgb):
 y=sum(a*b for a,b in zip(rgb,[.2126,.7152,.0722]))
 return [(rgb[0]-y)/y,(rgb[2]-y)/y]
wb=d['wb_gray_card']
x=[uv([(a*gain)**(1/2.2) for a,gain in zip(p['rgb'],[wb[0],1,wb[1]])]) for p in d['color'][:18]]
y=[uv(a) for a in d['nominal_rgb'][:18]]
def fit(a,b):
 aa=sum(u*u for u,v in a)+.055; ab=sum(u*v for u,v in a); bb=sum(v*v for u,v in a)+.055
 det=aa*bb-ab*ab
 au=sum(u*z for (u,v),z in zip(a,b)); bu=sum(v*z for (u,v),z in zip(a,b))
 return [(au*bb-bu*ab)/det,(bu*aa-au*ab)/det]
base=d['chroma_current']
def err(m,a,b):return sum((sum(m[i][j]*a[j] for j in range(2))-b[i])**2 for i in range(2))

w=.53
def m(a,b):
 f=[fit(a,[r[i] for r in b]) for i in range(2)]
 return [[base[i][j]*(1-w)+f[i][j]*w for j in range(2)] for i in range(2)]
assert [round((m(x,y)[i][j]-(i==j))*32) for i in range(2) for j in range(2)] == d['chroma_candidate_q5_delta']
assert all(abs(s.median(a['rgb'][1]/a['rgb'][i] for a in d['neutral'])-g)<1e-7 for i,g in zip((0,2),d['wb_gray_card']))
rmse=math.sqrt(s.mean(err(m(x[:k]+x[k+1:],y[:k]+y[k+1:]),x[k],y[k]) for k in range(len(x))))
assert abs(rmse-d['modeled_chroma_rmse_candidate_loo'])<1e-9
print('RAW profile anchors and Q5 coefficients reproduced; leave-one-out RMSE',round(rmse,6))
