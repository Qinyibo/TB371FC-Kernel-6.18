"""Read-only compare selected init paths in the user's QMP01 image to ACK."""
import sys,struct,hashlib,zlib,re,capstone
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'build-01a291a2-r2'
sys.path.insert(0,str(p))
from boot_read import parse,base
code=(p/'layout-check.py').read_text().split("if __name__==")[0].replace('return {name[1:]:y-x','return {name[1:]:(x,y)')
exec(code)
blob=zlib.decompress(parse(base())['kernel'],31)
syms=table(blob); rev={a:k for k,(a,b) in syms.items()}
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_LITTLE_ENDIAN)
for f in sys.argv[1:]:
 if f not in syms:print('unknown',f);continue
 a,b=syms[f];print(f,'len',b-a)
 for ins in md.disasm(blob[a:b],a):
  arg=ins.op_str
  def sub(m):
   n=int(m[1],16)
   return rev[n] if n in rev else (f'+{n-a:x}' if a<=n<=b else 'target')
  if ins.mnemonic.startswith(('b','cb','tb')):arg=re.sub(r'#0x([0-9a-f]+)',sub,arg)
  if ins.mnemonic in ('adrp','adr'):arg=arg.split(',')[0]+', ref'
  print(f'{ins.address-a:03x}',ins.mnemonic,arg)
