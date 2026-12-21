"""Pinned AOSP headers only. Cache archives and blob hashes locally."""
from pathlib import Path
import re,sys,json,concurrent.futures as ft,subprocess as sp,hashlib,base64,tarfile,io
C=Path(__file__).resolve().parent
D=C/'public';D.mkdir(exist_ok=True)
branch='refs/heads/android17-qpr2-release'
items={}
def add(name,repo,path,asfile=False):items[name]=(repo,path,asfile)
for part,ver in [('camera/provider',4),('camera/common',1),('camera/device',4),('camera/metadata',3),('common',2),('common/fmq',1),('graphics/common',7)]:
 name='android.hardware.'+part.replace('/','.')
 add('api-'+name,'hardware/interfaces',part+'/aidl/aidl_api/'+name+'/'+str(ver))
add('aidlcommonsupport','hardware/interfaces','common/support/include')
add('aidlsrc','hardware/interfaces','common/support/NativeHandle.cpp',True)
add('common-cam','system/media','camera/include')
add('libfmq','system/libfmq','include')
add('libbase','system/libbase','include')
add('liblog','system/logging','liblog/include')
for path in ['libutils/include','libutils/binder/include','libsync/include','libsystem/include','libcutils/include','libprocessgroup/include']:
 add(path.replace('/','-'),'system/core',path)
for part in ['ui','nativewindow','nativebase','math','ftl','binder/ndk']:
 add(('native-'+part).replace('/','-'),'frameworks/native','libs/'+part+'/include')
add('hw','hardware/libhardware','include_all')
add('graphics','system/core','libsystem/include/system')
for f in ['jpeglib.h','jerror.h','jconfig.h','jmorecfg.h']:add(f,'external/libjpeg-turbo',f,True)
add('jpeginfo','external/libjpeg-turbo','Android.bp',True)
add('camapi','hardware/interfaces','camera/provider/aidl/android/hardware/camera/provider/ICameraProviderCallback.aidl',True)
add('camdevice','hardware/interfaces','camera/device/aidl/android/hardware/camera/device/ICameraDevice.aidl',True)
add('AidlProviderInfo.cpp','frameworks/av','services/camera/libcameraservice/common/aidl/AidlProviderInfo.cpp',True)
add('AidlDeviceInfo.cpp','frameworks/av','services/camera/libcameraservice/common/aidl/AidlCameraDevice.cpp',True)
add('aosp-flash.cpp','frameworks/av','services/camera/libcameraservice/CameraFlashlight.cpp',True)
if len(sys.argv)>1:
 for arg in sys.argv[1:]:
  alias,pr,pth,how=arg.split(':');add(alias,pr,pth,how=='f')
 items={x:items[x] for x in (arg.split(':')[0] for arg in sys.argv[1:])}
def dl(repo,tgt):
 uri='https://android.googlesource.com/platform/'+repo+'/'+tgt
 for trial in range(2):
  p=sp.run(['C:/Windows/System32/curl.exe','--proto','=https','-fsSL','--max-time','22',uri],capture_output=True)
  if p.returncode==0 and len(p.stdout)>0:return p.stdout
  if b'404' in p.stderr:break
 raise ValueError(str(p.stderr[:78]))
def rev(repo):
 key=D/('revision-'+repo.replace('/','-')+'.txt')
 if not key.exists():
  ref='refs/heads/main' if repo=='prebuilts/vndk/v34' else branch
  val=json.loads(dl(repo,'+/'+ref+'?format=JSON')[4:])['commit']
  assert re.fullmatch('[a-f0-9]{40}',val)
  key.write_text(val)
 return key.read_text()
def do(name):
 repo,pth,blob=items[name]
 try:
  key=rev(repo);dest=D/(name if blob else name+'.tgz')
  if dest.is_file():data=dest.read_bytes()
  else:
   if blob:data=base64.b64decode(dl(repo,'+/'+key+'/'+pth+'?format=TEXT'),validate=True)
   else:
    data=dl(repo,'+archive/'+key+'/'+pth+'.tar.gz')
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as f:assert f.getmembers()
   dest.write_bytes(data)
  print('OK',name,len(data),flush=True)
  (D/(name+'.json')).write_text(json.dumps([repo,key,pth,hashlib.sha256(data).hexdigest()]))
 except Exception as exc:print('FAIL',name,str(exc)[:120],flush=True)
def commit(repo):
 try:rev(repo)
 except Exception as exc:print("commit failed",repo,str(exc)[:110],flush=True)
with ft.ThreadPoolExecutor(max_workers=6) as pool:
 list(pool.map(commit,sorted(set(x[0] for x in items.values()))))
 list(pool.map(do,items))
