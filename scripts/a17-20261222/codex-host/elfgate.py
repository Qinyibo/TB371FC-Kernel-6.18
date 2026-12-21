from pathlib import Path
import re,sys,json,subprocess as sp,hashlib
root=Path(__file__).resolve().parent
lib=root/'system-ref'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def reade(path,*args):return sp.check_output(['readelf','-W',*args,str(path)],text=True)
def exports(path,undefined=False):
    syms=set()
    for l in reade(path,'--dyn-syms').splitlines():
        row=l.replace('<OS specific>: 10','IFUNC').split()
        if len(row)<8 or not row[0].endswith(':')or row[4]not in ('GLOBAL','WEAK'):continue
        if undefined!=(row[6]=='UND'):continue
        if undefined and row[4]=='WEAK':continue
        name=row[7]
        if '@@' in name:syms.update([name.split('@')[0],name.replace('@@','@')])
        else:syms.add(name)
    return syms
def inspect(p):
    obj=reade(p,'-h','-l','-d','-n')
    assert 'AArch64' in obj and 'DYN 'in obj and 'GNU_RELRO' in obj
    assert 'RPATH' not in obj and 'RUNPATH' not in obj and 'TEXTREL' not in obj
    align=[int(l.split()[-1],16)for l in obj.splitlines()if l.strip().startswith('LOAD ')]
    assert len(align)>1 and min(align)>=16384
    deps=re.findall(r'Shared library: \[(.+?)\]',obj)
    return dict(sha256=sha(p),size=p.stat().st_size,buildId=re.search(r'Build ID: (\w+)',obj)[1],alignment=align,needed=deps,imports=len(exports(p,True)),exports=len(exports(p)))
def gate(group,candidate,base):
    actual=lib/('surfaceflinger' if group=='sf'else 'android.hardware.composer.hwc3-service.drm')
    data={k:inspect(p)for k,p in [('installed',actual),('control',base),('candidate',candidate)]}
    a,b,n=data.values()
    print(group, 'control exact',a['sha256']==b['sha256'],'candidate',n['sha256'],'size',n['size'])
    assert n['sha256']!=b['sha256']
    assert a['needed']==b['needed']==n['needed']
    assert exports(base)==exports(candidate)
    providers=set()
    source={}
    for name in a['needed']:
        path=lib/(group+'-libs')/name
        source[name]=sha(path)
        providers.update(exports(path))
    unversioned={}
    requests={}
    # Bionic find_verdef_version_index uses VER_NDX_GLOBAL when a
    # dependency has no definition for the requested symbol version.
    for line in reade(candidate,'-V').splitlines():
        if 'File: ' in line: provider=line.split('File: ')[1].split()[0]
        if 'Name: ' in line and 'Flags:' in line:requests[line.split('Name: ')[1].split()[0]]=provider
    missing=[]
    for sym in sorted(exports(candidate,True)-providers):
        plain,_,ver=sym.partition('@')
        if ver in requests and sym in exports(actual,True):
            path=lib/(group+'-libs')/requests[ver]
            if 'Version definition section' not in reade(path,'-V') and plain in exports(path):
                unversioned[sym]=path.name
                continue
        missing.append(sym)
    new=sorted(exports(candidate,True)-exports(actual,True))
    print('dependencies',len(source),'needed symbols',n['imports'],'new',len(new),'missing',len(missing),missing[:5])
    data.update(newImports=new,missing=missing,globalExports=unversioned,providers=source,matchingControl=a['sha256']==b['sha256'])
    dest=Path('/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6')/(group+'-abi.json')
    dest.write_text(json.dumps(data,indent=2)+'\n')
    assert not missing
if __name__=='__main__':gate(sys.argv[1],root/sys.argv[2],root/sys.argv[3])
