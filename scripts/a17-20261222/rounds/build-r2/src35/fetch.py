from pathlib import Path
import subprocess as sp,concurrent.futures as ft
def get(x):
 name,repo=x
 url='https://android.googlesource.com/platform/'+repo+'/+archive/refs/heads/android17-qpr2-release.tar.gz'
 f=name+'.tgz'
 sp.run(['curl.exe','-fsSL','--max-time','55',url,'-o',f],check=True)
 print(name,Path(f).stat().st_size,flush=True)
with ft.ThreadPoolExecutor(4) as pool:list(pool.map(get,[('base','system/libbase'),('gtest','external/googletest'),('fmt','external/fmtlib'),('log','system/logging')]))
