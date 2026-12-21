from pathlib import Path
import hashlib
for name,ext,count in [('TB35-871df407a951','bin',2),('TB35-1a02736d59ad','jpg',1)]:
 d=Path(name)
 original=(d/(name+'.'+ext)).read_bytes()
 copies=list(d.glob('received-*'))
 assert len(copies)==count and all(x.read_bytes()==original for x in copies)
 print(ext,len(original),hashlib.sha256(original).hexdigest(),len(copies),'byte-identical')
