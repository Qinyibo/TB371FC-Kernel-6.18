from pathlib import Path
import hashlib, re, sys
here=Path(__file__).resolve().parent
root=here.parent.parent
out=root/'OFFLINE-REVIEW-MERGED.md'
sources=[('OFFLINE-REVIEW-40-03.md','0b5b58ab2df1c54ec5fa876edd29c2cde71a7b88b5e186daa868224c0c185ad5'),('OFFLINE-REVIEW-19-36-17-23-26.md','2605885c41c01220b4d6b55538bab4147f2f54a361f86f0f5957623ea1a17de4')]
sha=lambda b:hashlib.sha256(b).hexdigest()
check=here/'merged.sha256'
def render():
 head=(here/'status.md').read_text(encoding='utf8').strip()
 assert all(re.search(r'(?m)^\| '+x+r' \|',head) for x in '40 03 19 36 17 23 26 33 08D'.split())
 body=[head,'\n## 两份原始核查\n','下方按原文保留两份报告，供追溯证据与分歧。报告引用的旧镜像、临时路径、建议命令和“唯一解”均属于历史材料。当前设备状态以本页上方复核与 BASELINE.md 为准。']
 for p,h in sources:
  raw=(root/p).read_bytes()
  assert sha(raw)==h,p
  lines=raw.decode('utf-8-sig').strip().splitlines()
  body+=['',f'### {p}','','原件 SHA-256 为 '+h+'。','','<details>','<summary>展开原始报告</summary>','',*['> '+s for s in lines],'','</details>']
 return ('\n'.join(body)+'\n').encode()
blob=render()
for f in (out,Path(sys.argv[1])/out.name):
 if f.exists() and f.read_bytes()!=blob:
  assert check.is_file() and sha(f.read_bytes())==check.read_text().strip(),str(f)+' changed outside generator'
for f in (out,Path(sys.argv[1])/out.name):
 f.write_bytes(blob)
 assert f.read_bytes()==blob
check.write_text(sha(blob)+'\n')
print('2 inputs verified, 9 items, both full reports retained, 2 copies verified',len(blob),sha(blob))
