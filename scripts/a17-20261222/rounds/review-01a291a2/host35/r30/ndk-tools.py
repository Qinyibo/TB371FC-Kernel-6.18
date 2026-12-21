import io,zipfile,re,sys,pathlib,subprocess,concurrent.futures,tarfile,hashlib
from pathlib import Path
url='https://dl.google.com/android/repository/android-ndk-r30-linux.zip'
offset=736902552
z=zipfile.ZipFile('central.zip')
base='android-ndk-r30/toolchains/llvm/prebuilt/linux-x86_64/'
def needed(n):
    return n in ('bin/clang-21','bin/clang','bin/clang++','bin/lld','bin/ld.lld','bin/aarch64-linux-android36-clang++','lib/libc_musl.so','lib/libc++.so','lib/libc++.so.1','lib/libc++abi.so','lib/libunwind.so') or n.startswith(('lib/clang/21/include/','lib/x86_64-unknown-linux-musl/libc++','lib/x86_64-unknown-linux-musl/libunwind.so'))
files=sorted([i for i in z.infolist() if i.filename.startswith(base) and needed(i.filename[len(base):]) and not i.is_dir()],key=lambda i:i.header_offset)
spans=[]
for f in files:
    a=f.header_offset+offset
    b=a+len(f.filename)+f.compress_size+300
    if not spans or a-spans[-1][1]>100000:spans.append([a,b])
    else:spans[-1][1]=b
def fetch(pair):
    a,b=pair
    p=Path(f'tool-{a}-{b}')
    if not p.exists() or p.stat().st_size!=b-a+1:
        subprocess.run(['curl.exe','-fsSL','--max-time','65','--retry','1','-r',f'{a}-{b}',url,'-o',str(p)],check=True)
    assert p.stat().st_size==b-a+1
    return (a,p.read_bytes())
blocks=[(k,min(b,k+4999999)) for a,b in spans for k in range(a,b+1,5000000)]
print(len(files),len(blocks),sum(b-a for a,b in blocks),flush=True)
with concurrent.futures.ThreadPoolExecutor(5) as pool:parts=dict(pool.map(fetch,blocks))
with tarfile.open('ndk-tools.tar','w') as t:
    for a,b in spans:
        z.fp=io.BytesIO(b''.join(parts[k] for k in range(a,b+1,5000000)))
        for f in [i for i in files if a<=i.header_offset+offset<=b]:
            f.header_offset-=a-offset
            f._end_offset-=a-offset
            data=z.read(f)
            name=f.filename[len(base):]
            assert '..' not in name.split('/')
            ti=tarfile.TarInfo(name)
            if f.external_attr>>28==10:
                ti.type=tarfile.SYMTYPE;ti.linkname=data.decode()
                assert not ti.linkname.startswith('/') and '..' not in ti.linkname
            else:ti.size=len(data);ti.mode=0o755 if name.startswith('bin/') else 0o644
            t.addfile(ti,io.BytesIO(data))
print('CRC passed',hashlib.sha256(Path('ndk-tools.tar').read_bytes()).hexdigest())
