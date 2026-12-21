"""Offline ELF, build and loader checks. Never emits a symbol table."""
from pathlib import Path
from hashlib import sha256
import struct,sys
def check(ok,msg):
 if not ok: raise ValueError(msg)
def sha(b):return sha256(b).hexdigest()
def cstr(data,i):
 return data[i:data.index(0,i)].decode()
def sections(path):
 b=Path(path).read_bytes()
 check(b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',b,18)[0]==183,'ELF64 AArch64')
 off=struct.unpack_from('<Q',b,40)[0]; width,count,idx=struct.unpack_from('<HHH',b,58)
 check(width==64 and idx<count and count>0,'sections')
 headers=[struct.unpack_from('<IIQQQQIIQQ',b,off+64*k) for k in range(count)]
 def content(h):
  return b[h[4]:h[4]+h[5]] if h[1]!=8 else b''
 names=content(headers[idx])
 return {cstr(names,h[0]):content(h) for h in headers}
def versions(s):
 raw=s.get('__versions',b'')
 check(len(raw)%64==0,'bad __versions size')
 return {cstr(raw,i+8):struct.unpack_from('<Q',raw,i)[0] for i in range(0,len(raw),64)}
def modinfo(s):
 return [x.decode() for x in s['.modinfo'].split(b'\x00') if x]
def symtab(s):
 return [(cstr(s['.strtab'],ix),typ,k,p,l) for ix,typ,oth,k,p,l in struct.iter_unpack('<IBBHQQ',s['.symtab']) if ix]
def imports(s):return {n for n,t,k,_,_ in symtab(s) if not k and t>>4 in {1,2}}
def bid(s):return s['.note.gnu.build-id'][16:].hex()
def symbols(data):
 return {line.split('\t')[1]:int(line.split('\t')[0],16) for line in data.splitlines() if line}
def compare(f1,f2):
 a,b=map(sections,(f1,f2))
 print('id',bid(a),bid(b))
 print('sections',[(key,len(a.get(key,b'')),len(b.get(key,b''))) for key in list(dict.fromkeys([*a,*b])) if a.get(key)!=b.get(key)])
 print('version differences',[key for key in set(versions(a))|set(versions(b)) if versions(a).get(key)!=versions(b).get(key)])
 print('metadata differences',set(modinfo(a))^set(modinfo(b)))
 print('symbol delta',sorted({n for n,*_ in symtab(a)}^{n for n,*_ in symtab(b)})[:25])
 print('import delta',sorted(imports(a)^imports(b)))
if __name__=='__main__':compare(*sys.argv[1:])
