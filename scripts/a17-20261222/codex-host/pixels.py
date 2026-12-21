"""Independent CPU reference for 128x32 P010. Raw samples are 32-bit RGBA floats."""
from pathlib import Path
import sys,struct,math,json,hashlib,functools
def blocks(path):
    with path.open('rb') as f:
        while (head:=f.read(32)):
            kind,model,rng,linear,xoff,yoff,w,h=struct.unpack('<8I',head)
            assert w==128 and h==32
            pixels=list(struct.iter_unpack('<4f',f.read(w*h*16)))
            assert len(pixels)==w*h and all(math.isfinite(v) for p in pixels for v in p)
            yield (kind,model,rng,linear,xoff,yoff),pixels
def uv(cx,cy):
    if cy<6:return 512,512
    if cy<12:return [(512,512),(688,512),(512,688),(350,512),(512,350),(640,448),(416,664),(640,640)][cx//8]
    return (656 if cx%2 else 368,616 if cy%2 else 408)
@functools.lru_cache(maxsize=None)
def expected(model,narrow,linear,xoff,yoff):
    def sample(x,y):
        Y=128*y+x if y<8 else 64+int((x//2)*876/63+0.5) if y<12 else 502
        if not linear:
            cb,cr=uv(x//2,y//2)
        else:
            u=min(max(x/2-xoff/4,0),63)
            v=min(max(y/2-yoff/4,0),15)
            cb=cr=0.
            for i in {int(u),math.ceil(u)}:
                for j in {int(v),math.ceil(v)}:
                    s,t=uv(i,j)
                    weight=(1-abs(i-u))*(1-abs(j-v))
                    cb+=s*weight;cr+=t*weight
        if model==0:return cr/1023,Y/1023,cb/1023,1.
        kR,kB={2:(.2126,.0722),4:(.2627,.0593)}[model]
        y=(Y-64)/876 if narrow else Y/1023
        b=y+2*(1-kB)*(cb-512)/(896 if narrow else 1023)
        r=y+2*(1-kR)*(cr-512)/(896 if narrow else 1023)
        g=(y-kR*r-kB*b)/(1-kR-kB)
        return r,g,b,1.
    return [sample(x,y) for y in range(32) for x in range(128)]
def assess(path,verbose=True):
    records=[]
    for key,obs in blocks(path):
        kind,model,narrow,linear,xoff,yoff=key
        want=expected(*key[1:])
        error=[max(abs(a-b) for a,b in zip(p,q)) for p,q in zip(obs,want)]
        gray=[p[1] for p in obs[:1024]]
        err=max(error)
        i=error.index(err)
        rows=[max(error[y*128:y*128+128]) for y in range(32)]
        item=dict(case=key,errMax=err,errCodes=err*1023,grayLevels=len(set(gray)),descents=sum(a>b for a,b in zip(gray,gray[1:])),alpha=sum(p[3]==1 for p in obs),solid=max(rows[13:23]),edges=max(rows[24:]),worst=[i%128,i//128],actual=obs[i],expected=want[i],blue=obs[16*128+24],red=obs[16*128+40],zero=gray[0],top=gray[-1],hash=hashlib.sha256(b''.join(struct.pack('<4f',*p) for p in obs)).hexdigest())
        if verbose and (kind==0 or model==0):
            print(''.join(map(str,key)),item['grayLevels'],item['alpha'],'%.4g %.4g %.4g'%(err,item['solid'],item['edges']),item['worst'],['%.4f'%v for v in obs[i]],['%.4f'%v for v in want[i]])
        records.append(item)
    cases=[t['case'] for t in records]
    assert len(cases)==len(set(cases))
    return records
if __name__=='__main__':
    path=Path(sys.argv[1]);rec=assess(path)
    print('records',len(rec),'equal outputs per case',len(set(r['hash']for r in rec)),'maxErrors',[max((v['errMax'] for v in rec if v['case'][0]==k),default=None)for k in range(3)])
    path.with_suffix('.results.json').write_text(json.dumps(rec,indent=2)+'\n')
