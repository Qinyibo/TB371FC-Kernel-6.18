from pathlib import Path
import struct,re,hashlib
def words(buf):
    if len(buf)%4:raise ValueError("not cells")
    return list(struct.unpack('>'+str(len(buf)//4)+'I',buf))
def read_tree(buf):
    magic,length,st,strings,rsv,ver,last,cpu,lsz,ssz=struct.unpack_from('>10I',buf,0)
    assert magic==0xd00dfeed and length<=len(buf) and ver>=17 and strings+lsz<=length and st+ssz<=length
    names=buf[strings:strings+lsz]
    p=st;nodes={};stack=[]
    while p<st+ssz:
        token=struct.unpack_from('>I',buf,p)[0];p+=4
        if token==1:
            end=buf.index(b'\0',p)
            stack.append(buf[p:end].decode('ascii'));p=(end+4)&~3
            key='/'.join(stack) or '/'
            assert key not in nodes
            nodes[key]={}
        elif token==2:
            stack.pop()
        elif token==3:
            n,off=struct.unpack_from('>II',buf,p);p+=8
            k=names[off:names.index(b'\0',off)].decode('ascii')
            key='/'.join(stack) or '/'
            assert k not in nodes[key] and p+n<=st+ssz
            nodes[key][k]=buf[p:p+n];p=(p+n+3)&~3
        elif token==4:continue
        elif token==9:
            assert not stack
            return nodes
        else:raise ValueError(token)
    raise ValueError("FDT_END missing")
def overlays(buf):
    magic,size,hs,es,num,off,page,version=struct.unpack_from('>8I',buf,0)
    assert magic==0xd7b7ab1e and 32<=hs<=off and es>=32 and off+num*es<=size<=len(buf) and version==0
    for i in range(num):
        n,pos,*params=struct.unpack_from('>8I',buf,off+i*es)
        assert pos+n<=size
        yield i,params,buf[pos:pos+n]
def fmt(x):
    if not x: return True
    if x.endswith(b'\0') and re.fullmatch(b'[\x20-\x7e\x00]+',x) and x[0]:return x.rstrip(b'\0').decode('ascii')
    if len(x)%4==0:return words(x)
    return x.hex()
DTBO=Path('E:/TB371FC-Recovered-20261217/dtbo_a.img')
if __name__=='__main__':
    b=DTBO.read_bytes()
    print(hashlib.sha256(b).hexdigest())
    for i,params,dt in overlays(b):
        nodes=read_tree(dt)
        match=[k for k,a in nodes.items() if 'nt36532' in k.lower() or b'nt36532' in a.get("qcom,mdss-dsi-panel-name",b'').lower()]
        if match:print(i,len(match),match[0][:130])
        if i==2:
            print('selected',params,len(nodes),len(dt))
            for k,a in nodes.items():
                if any('hdr-enabled' in j for j in a) or (k in match and 'qcom,mdss-dsi-panel-name' in a):
                    print(k,{j:fmt(x) for j,x in a.items() if any(y in j for y in ('panel-name','hdr','brightness','blackness','primaries','-bpp','bit-per-pixel','bit-per-component')) and len(x)<120})
