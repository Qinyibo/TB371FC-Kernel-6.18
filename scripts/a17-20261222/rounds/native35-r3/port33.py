"""Read USB topology only for the wired TB371FC. No identifiers in output."""
import ctypes as c,struct as st,uuid,sys,re,os,subprocess as sp
from ctypes import wintypes as w
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'build-01a291a2-r2'))
from live10 import run,sh,identity,dual,check
from fbguard import trusted
import json
cfg=c.WinDLL('cfgmgr32',use_last_error=True);k=c.WinDLL('kernel32',use_last_error=True)
guid=c.create_string_buffer(uuid.UUID('f18a0e88-c30c-11d0-8815-00a0c906bed8').bytes_le)
def cm(x):
 if x!=0:raise OSError('Configuration Manager status '+hex(x))
def parent(instance):
 node=w.ULONG();up=w.ULONG()
 cm(cfg.CM_Locate_DevNodeW(c.byref(node),c.c_wchar_p(instance),0))
 cm(cfg.CM_Get_Parent(c.byref(up),node,0))
 b=c.create_unicode_buffer(1024)
 cm(cfg.CM_Get_Device_IDW(up,b,len(b),0))
 a=w.ULONG();size=w.ULONG(4);typ=w.ULONG()
 cm(cfg.CM_Get_DevNode_Registry_PropertyW(node,0x1d,c.byref(typ),c.byref(a),c.byref(size),0))
 check(typ.value==4 and 0<a.value<256,'port address type or range')
 return b.value,a.value
def getpath(ins):
 n=w.ULONG();name=c.c_wchar_p(ins)
 cm(cfg.CM_Get_Device_Interface_List_SizeW(c.byref(n),guid,name,0))
 check(2<n.value<65536,'one present USB hub')
 z=c.create_unicode_buffer(n.value)
 cm(cfg.CM_Get_Device_Interface_ListW(guid,name,z,n,0))
 check(n.value==len(z.value)+2 and z.value.lower().startswith('\\\\?\\usb#'),'unique USB interface')
 return z.value
k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
k.CreateFileW.restype=w.HANDLE
k.DeviceIoControl.argtypes=[w.HANDLE,w.DWORD,c.c_void_p,w.DWORD,c.c_void_p,w.DWORD,c.POINTER(w.DWORD),c.c_void_p]
k.DeviceIoControl.restype=w.BOOL
k.CloseHandle.argtypes=[w.HANDLE]
def query(h,fn,n,params):
 check(fn in [274,277,278,279],'read-only request')
 b=c.create_string_buffer(n);st.pack_into('<'+'I'*len(params),b,0,*params)
 ret=w.DWORD()
 if not k.DeviceIoControl(h,(0x22<<16)|(fn<<2),b,n,b,n,c.byref(ret),None):
  raise OSError('USB request '+str(fn)+' error '+str(c.get_last_error()))
 check(ret.value>=16 and (fn==277 or st.unpack_from('<I',b)[0]==params[0]),'short read')
 return b.raw[:ret.value]
def portinfo(h,idx,checkid=False):
 props=query(h,278,4096,[idx,0,0,0])
 length,flags,ix,ss=st.unpack_from('<IIHH',props,4)
 check(length<=len(props),'short connector properties')
 addr=props[16:length].decode('utf-16-le').rstrip('\0')
 v2=query(h,279,16,[idx,16,4])
 prot,sf=st.unpack_from('<II',v2,8)
 if not checkid:
  print('companion port',idx,'USB3',bool(prot&4),'operating SS',bool(sf&1),'maps back to',ss)
  return ss,addr
 v1=query(h,274,4096,[idx])
 check(len(v1)>=35,'missing EX')
 status=st.unpack_from('<I',v1,31)[0]
 v,p=st.unpack_from('<HH',v1,12)
 if checkid:check(status==1 and v==0x18d1 and p==pid,'target changed')
 print('port',idx,'user_connectable',bool(flags&1),'type-C',bool(flags&8),'companion',ss,'port protocols',','.join(l for bit,l in [(1,'1.1'),(2,'2.0'),(4,'3.x')] if bit&prot),'status',status)
 if checkid:
  print('target PID %04x bcdUSB=%04x speed=%s SS-active=%s SS-capable=%s SSP-active=%s SSP-capable=%s'%(p,st.unpack_from('<H',v1,6)[0],{0:'Low',1:'Full',2:'High',3:'Super'}.get(v1[23],v1[23]),bool(sf&1),bool(sf&2),bool(sf&4),bool(sf&8)))
 return ss,addr
u,t=dual()
sig=identity(u)
check(trusted(sig[1],json.loads((Path(__file__).resolve().parents[1]/'build-01a291a2-r2/.local-10A.json').read_text())),'target')
pid=int(sh(u,'su 0 cat /config/usb_gadget/g1/idProduct'),0)
check(pid in [0x4ee7,0x4ee2,0x4ee6,0x4ee4],'mode')
p,port=parent('USB\\VID_18D1&PID_%04X\\%s'%(pid,sig[1]))
check(p.upper().startswith('USB\\'),'not a USB parent')
print('root hub',p.upper().startswith('USB\\ROOT_HUB'))
path=getpath(p)
handle=k.CreateFileW(path,0,3,None,3,0,None)
if handle==c.c_void_p(-1).value:raise OSError('hub open '+str(c.get_last_error()))
try:
 ss,addr=portinfo(handle,port,True)
 if ss and addr:
  if addr.lower().split('usb#')[-1]==path.lower().split('usb#')[-1]:
   back,_=portinfo(handle,ss)
   print('same hub reciprocal mapping',back==port)
  else:print('companion on another logical hub')
 if sys.argv[1:]==['map']:
  hub=query(handle,277,256,[0]);kind,n=st.unpack_from('<IH',hub)
  check(kind==1 and 0<n<=255,'unsupported root hub')
  print('logical ports',n)
  for i in range(1,n+1):
   prop=query(handle,278,4096,[i,0,0,0])
   feat,ix,other=st.unpack_from('<IHH',prop,8)
   proto=st.unpack_from('<I',query(handle,279,16,[i,16,4]),8)[0]
   print('port',i,'connector',feat&1,'USB3',bool(proto&4),'companion',other,'typeC',bool(feat&8))
finally:k.CloseHandle(handle)
check(identity(u)==sig,'USB changed')
