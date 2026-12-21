from pathlib import Path
import sys,hashlib,tarfile,shutil,json,subprocess as sp,re
C=Path(__file__).resolve().parent; D=C/'public'
x=Path(sys.argv[1]); x.mkdir(exist_ok=True)
def directory(name):
 d=x/name;d.mkdir(exist_ok=True,parents=True);return d
for j in sorted(D.glob('*.json')):
 repo,rev,path,sha=json.loads(j.read_text())
 tgz=D/(j.stem+'.tgz')
 if not tgz.exists():continue
 assert hashlib.sha256(tgz.read_bytes()).hexdigest()==sha
 if j.stem=='graphics':continue
 if j.stem.startswith('api-'):dst=directory('api/'+j.stem[4:])
 else:dst=directory('h/'+j.stem)
 with tarfile.open(tgz,mode='r:gz') as tf:
  for item in tf:
   if not item.isfile():continue
   file=(dst/item.name).resolve()
   assert dst.resolve() in file.parents
   file.parent.mkdir(parents=True,exist_ok=True)
   file.write_bytes(tf.extractfile(item).read())
for name in ['jpeglib.h','jerror.h','jconfig.h','jmorecfg.h','aidlsrc']:
 assert hashlib.sha256((D/name).read_bytes()).hexdigest()==json.loads((D/(name+'.json')).read_text())[3]
 shutil.copy(D/name,directory('h/jpeg')/name if name.endswith('.h') else x/'NativeHandle.cpp')
src=C.parents[1]/'TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc/camera/aidl'
for f in ['CameraProvider.cpp','CameraProvider.h','CamssSensor.cpp','CamssSensor.h','main.cpp','Android.bp']:
 shutil.copy(src/f,directory('original')/f)
st=Path('/root/ug35-r2/staging')
sv=st/'bin/hw/android.hardware.camera.provider-service.tb371fc'
assert hashlib.sha256(sv.read_bytes()).hexdigest()=='0864845154b796e6375289798dfdddb73c54f70e649facf00e4fb8302d7a3686'
shutil.copy(sv,x/'installed')
needed=re.findall(r'Shared library: \[(.+?)\]',sp.check_output(['readelf','-d',sv],text=True))
for n in needed:
 if n in ('libm.so','libdl.so','libc.so','liblog.so'):continue
 source=st/'lib64'/n
 if not source.is_file():source=C/'system'/n
 assert source.is_file(),n
 shutil.copy(source,directory('libs')/n)
nd=Path('/root/usb-a17.uyqGXf/build/usb35/nd30/sysroot/usr/include/c++/v1')
site=(nd/'__config_site').read_text()
assert site.count('#define _LIBCPP_ABI_NAMESPACE __ndk1')==1 and '#define _LIBCPP_ABI_VERSION 1' in site
(directory('site')/'__config_site').write_text(site.replace('#define _LIBCPP_ABI_NAMESPACE __ndk1','#define _LIBCPP_ABI_NAMESPACE __1'))
print('prepared',len(needed),'direct links',len(list((x/'api').glob('*/.hash'))),'frozen packages')
