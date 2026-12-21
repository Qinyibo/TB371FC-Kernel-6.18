"""python replay19.py /absolute/repair/root from scratch directory with 19-source.patch."""
from pathlib import Path
import sys,subprocess,hashlib,re
root=Path(sys.argv[1])
orig=root/'incoming-desktop/20261219-195514/capture-text/TB371FC-20261215-P0/P1V05/source/hevc-main.patch'
text=orig.read_text()
work=Path('replay19')
work.mkdir()
Path('main-lf.patch').write_bytes(text.encode())
def blob(data):
 return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\x00'+data).hexdigest()
def apply(*args):
 subprocess.run(['git','-c','core.autocrlf=false','apply',*args],cwd=work,check=True)
files=[]
for part in text.split('diff --git ')[1:]:
 a,b=re.search(r'^index (\w+)\.\.(\w+)',part,re.M).groups()
 name=re.search(r'^\+\+\+ candidate/(.+)$',part,re.M)[1]
 assert not Path(name).is_absolute() and '..' not in Path(name).parts
 path=work/name
 path.parent.mkdir(parents=True,exist_ok=True)
 data=(root/'round1/v4l2'/name).read_text().encode()
 path.write_bytes(data)
 assert blob(data).startswith(b),name
 files.append((path,a,b))
print('candidate blob matches',len(files))
apply('-R','../main-lf.patch')
for path,a,b in files:assert blob(path.read_bytes()).startswith(a),path
print('pre-P1V05 blob matches',len(files))
apply('../main-lf.patch')
for path,a,b in files:assert blob(path.read_bytes()).startswith(b),path
apply('../19-source.patch')
apply('--reverse','--check','../19-source.patch')
print('PASS P1V05 reapplied then 19-source applied and reverse-checked')
