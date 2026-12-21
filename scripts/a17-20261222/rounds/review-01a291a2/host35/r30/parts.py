import io,zipfile,re,sys,pathlib,subprocess,concurrent.futures,tarfile,hashlib
from pathlib import Path
url='https://dl.google.com/android/repository/android-ndk-r30-linux.zip'
offset=736902552
z=zipfile.ZipFile('central.zip')
base='android-ndk-r30/toolchains/llvm/prebuilt/linux-x86_64/'
def needed(n):
    return (n.startswith('sysroot/usr/include/') or re.fullmatch(r'sysroot/usr/lib/aarch64-linux-android/(36/[^/]+|libc\+\+_static.a|libc\+\+abi.a|libunwind.a|libandroid_support.a|libcompiler_rt-extras.a)',n)
       or re.fullmatch(r'lib/clang/[^/]+/lib/linux/(aarch64/)?(libclang_rt.builtins[-a-z0-9_]*.a|libunwind.a|clang_rt.crt(begin|end)[-a-z0-9_]*.o)',n))
files=sorted([i for i in z.infolist() if i.filename.startswith(base) and needed(i.filename[len(base):]) and not i.is_dir()],key=lambda i:i.header_offset)
spans=[]
for f in files:
    a=f.header_offset+offset
    b=a+len(f.filename)+f.compress_size+300
    if not spans or a-spans[-1][1]>131072 or b-spans[-1][0]>3500000:spans.append([a,b])
    else:spans[-1][1]=b
print(len(files),sum(f.compress_size for f in files),spans,flush=True)
def fetch(pair):
    a,b=pair
    p=Path(f'range-{a}-{b}')
    if not p.exists() or p.stat().st_size!=b-a+1:
        subprocess.run(['curl.exe','-fsSL','--max-time','90','-r',f'{a}-{b}',url,'-o',str(p)],check=True)
    assert p.stat().st_size==b-a+1
    return (a-offset,p.read_bytes())
if 'fetch' in sys.argv:
    with concurrent.futures.ThreadPoolExecutor(4) as pool:parts=dict(pool.map(fetch,spans))
    with tarfile.open('sysroot.tar','w') as t:
        for f in files:
            loc=f.header_offset
            start=max(j for j in parts if j<=loc)
            z.fp=io.BytesIO(parts[start])
            f.header_offset-=start
            f._end_offset-=start
            data=z.read(f)
            name=f.filename[len(base):]
            assert '..' not in name.split('/')
            ti=tarfile.TarInfo(name)
            if f.external_attr>>28==10:
                print("link",name,data);ti.type=tarfile.SYMTYPE;ti.linkname=data.decode()
                assert not ti.linkname.startswith('/') and '..' not in ti.linkname
            else:ti.size=len(data)
            t.addfile(ti,io.BytesIO(data))
    print("verified CRC",hashlib.sha256(Path('sysroot.tar').read_bytes()).hexdigest())
