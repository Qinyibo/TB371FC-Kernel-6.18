"""Replay the historical byte count through two native wired binary shell streams, without a second tablet file."""
import sys,subprocess as sp,re,json,time,hashlib,socket,struct
def rec(s,n):
 out=bytearray()
 while len(out)<n:
  buf=s.recv(n-len(out))
  if not buf:raise EOFError
  out.extend(buf)
 return bytes(out)
def service(s,request):
 s.sendall(('%04x'%len(request)).encode()+request)
 check(rec(s,4)==b'OKAY','ADB local service')
def raw_sync(outgoing,expected):
 with socket.create_connection(('127.0.0.1',5037),timeout=14) as s:
  service(s,('host:transport-id:'+u).encode())
  service(s,b'shell,v2,raw:sha256sum' if outgoing else ('shell,v2,raw:head -c '+str(n)+' '+path).encode())
  if outgoing:
   for k in range(0,n,16384):
    data=b[k:k+16384];s.sendall(struct.pack('<BI',0,len(data))+data)
  s.sendall(struct.pack('<BI',4,0))
  dst=bytearray()
  while True:
   kind,count=struct.unpack('<BI',rec(s,5));check(count<=1048576,'frame length')
   data=rec(s,count)
   if kind==3:
    check(data==b'\x00','remote exit');break
   check(kind==1,'unexpected non-data')
   dst.extend(data);check(len(dst)<=(100 if outgoing else n),'response length')
  if outgoing:check(dst.split()[0]==expected.encode(),'usb OUT digest')
  else:check(dst==b,'usb IN data')
from pathlib import Path
Q=Path(__file__).resolve().parent
P=Q.parent/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from live10 import dual,adb,sh,identity,check
from fbguard import trusted
u,w=dual();sig=identity(w)
check(trusted(sig[1],json.loads((P/'.local-10A.json').read_text())),'pair')
check(sh(w,'cat /sys/class/udc/*/state')=='configured','USB')
def stage():
 return sh(w,'dumpsys power | grep "^  mWakefulness="; grep -w dwc3 /proc/interrupts | cut -c 1-56; cat /sys/power/suspend_stats/success').replace('\n',' ')
m=json.loads((Q/'stream01/test.json').read_text());key=m['id']
check(re.fullmatch(r'TB01-[a-f0-9]{14}',key),'key')
n=109772800
with (Q/'stream01'/(key+'.bin')).open('rb') as f:b=f.read(n)
check(len(b)==n,'count');hx=hashlib.sha256(b).hexdigest()
path='/sdcard/Download/'+key+'/'+key+'.bin'
check(sh(u,'test ! -L '+path+' && stat -c %s '+path)==str(2**30),'test sample')
for action in ['out','in']:
 before=stage();print('before',action,before,flush=True)
 check(sys.argv[1] in ['Awake','Asleep'] and 'mWakefulness='+sys.argv[1] in before,'screen')
 start=time.monotonic()
 raw_sync(action=='out',hx)
 dt=time.monotonic()-start
 print('PASS',action,n,hx,round(n/2**20/dt,2),'MiB/s',stage(),flush=True)
check(sig==identity(w)==identity(u),'same pair')
