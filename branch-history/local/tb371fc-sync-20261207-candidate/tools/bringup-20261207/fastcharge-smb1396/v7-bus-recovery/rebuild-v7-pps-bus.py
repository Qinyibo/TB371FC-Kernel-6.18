from pathlib import Path
import hashlib, struct, subprocess, sys
if len(sys.argv) != 2:
 raise SystemExit('Usage: run in an empty output directory: rebuild-v7-pps-bus.py /path/to/verified/v7/boot_a.img')
base = Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(base).hexdigest() == 'a5ae56b9a6231371cdbc42a777da69040d368ee7fd7e29a3b6703223f4f6ee71'
u=lambda n:struct.unpack_from('<I',base,n)[0]
pg=u(36); align=lambda n:(n+pg-1)//pg*pg
assert base[:8]==b'ANDROID!' and pg==4096 and u(40)==2 and u(24)==u(1632)==0
rs=pg+align(u(8)); ds=rs+align(u(16)); end=ds+align(u(1648))
ker,rd,dt=base[pg:pg+u(8)],base[rs:rs+u(16)],base[ds:ds+u(1648)]
def bootid(dtb):
 h=hashlib.sha1()
 for part in (ker,rd,b'',b'',dtb):
  h.update(part); h.update(struct.pack('<I',len(part)))
 return h.digest()
assert base[576:596]==bootid(dt) and not any(base[end:])
assert len(dt)==struct.unpack_from('>I',dt,4)[0]
name='board-pps-bus.dtb'; raw='board-v7.dtb'; Path(raw).write_bytes(dt); Path(name).write_bytes(dt)
node='/soc@0/geniqup@8c0000/i2c@888000'
def read(d, prop):
 return subprocess.check_output(['fdtget',d,node,prop],text=True).strip()
assert read(raw,'status')=='disabled' and read(raw,'compatible')=='qcom,geni-i2c'
subprocess.run(['fdtput','-t','s',name,node,'status','okay'],check=True)
subprocess.run(['fdtput','-t','u',name,node,'clock-frequency','400000'],check=True)
assert read(name,'status')=='okay'
assert subprocess.check_output(['fdtget','-t','u',name,node,'clock-frequency'],text=True).strip()=='400000'
dt1=Path(name).read_bytes()
header=bytearray(base[:pg]); struct.pack_into('<I',header,1648,len(dt1)); header[576:596]=bootid(dt1)
new=bytes(header)+base[pg:ds]+dt1+bytes(align(len(dt1))-len(dt1))
assert len(new)<=len(base) and new[pg:ds]==base[pg:ds]
Path('boot_a-DO-NOT-FLASH.img').write_bytes(new+bytes(len(base)-len(new)))
