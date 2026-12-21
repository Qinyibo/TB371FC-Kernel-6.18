"""Download the Android 17 QPR2 host packing tools and signed Linux tools for an isolated build."""
import json,subprocess as sp,base64,hashlib,concurrent.futures as ft,sys
from pathlib import Path
v=Path(__file__).resolve().parent
folder=v/'host'
folder.mkdir(exist_ok=True)
def fetch(url):
 return sp.check_output(['curl.exe','-fsSL','--max-time','45','--retry','1',url])
g='https://android.googlesource.com/platform/system/tools/mkbootimg/+/'
tag='refs/heads/android17-qpr2-release'
ref=folder/'source.id'
if not ref.exists():
 info=json.loads(fetch(g+tag+'?format=JSON')[4:])
 ref.write_text(info['commit'])
commit=ref.read_text().strip()
assert len(commit)==40
def get(n):
 dest=folder/n
 if not dest.exists():
  if n.endswith('.apk'):
   data=fetch('https://dl-cdn.alpinelinux.org/alpine/v3.23/main/x86_64/'+n)
  else:
   data=base64.b64decode(fetch(g+commit+'/'+n+'?format=TEXT'))
  dest.parent.mkdir(exist_ok=True)
  dest.write_bytes(data)
 print(hashlib.sha256(dest.read_bytes()).hexdigest(),n,flush=True)
with ft.ThreadPoolExecutor(5) as pool:
 list(pool.map(get,sys.argv[1:] or ['gzip-1.14-r3.apk','kmod-34.2-r1.apk','kmod-libs-34.2-r1.apk','mkbootimg.py','unpack_bootimg.py','gki/generate_gki_certificate.py']))
print('TOOLS_OK')
