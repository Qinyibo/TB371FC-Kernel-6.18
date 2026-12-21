from wifi8 import *
import base64,tarfile,io
w=Path(__file__).parent
d=pair();d.verify();t=d.u
dst=w/'metaW08'
dst.mkdir(exist_ok=True)
try:
    dirs=['system','vendor','system_ext','product','odm']
    for part in dirs:(dst/part).mkdir(exist_ok=True)
    srcs=['apex/apex-info-list.xml']
    for part in ['system','system_ext','vendor']:
        srcs+=[part+'/etc/vintf',part+'/etc/init',part+'/etc/passwd']
    srcs+=['system/etc/selinux/plat_property_contexts','system_ext/etc/selinux/system_ext_property_contexts','vendor/etc/selinux/vendor_property_contexts']
    for name in root(t,'ls -d /apex/*/etc/vintf 2>/dev/null|grep -v @').splitlines():
        check(re.fullmatch(r'/apex/[0-9A-Za-z_.-]+/etc/vintf',name),'APEX path')
        srcs.append(name[1:])
    payload=base64.b64decode(root(t,'cd /; tar -cf - '+' '.join(srcs)+' |base64',40))
    names=[]
    with tarfile.open(fileobj=io.BytesIO(payload))as f:
        for item in f:
            check(not item.name.startswith('/')and '..'not in Path(item.name).parts,'path')
            if item.isdir():continue
            if item.issym():
                print('metadata link',item.name);continue
            if not item.isfile():raise ValueError(item.name)
            if not (item.name.endswith(('.xml','.rc','_property_contexts','passwd','.json'))):continue
            dest=dst/item.name
            dest.parent.mkdir(exist_ok=True,parents=True)
            raw=f.extractfile(item).read()
            if dest.exists():check(dest.read_bytes()==raw,'metadata drift '+item.name)
            else:dest.write_bytes(raw)
            names.append(item.name)
    cfg=base64.b64decode(root(t,'zcat /proc/config.gz | base64'))
    check(hashlib.sha256(cfg).hexdigest()=='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3','config')
    (dst/'running.config').write_bytes(cfg)
    print('system metadata',len(names),'VINTF',len([n for n in names if '/vintf/' in n]),'active APEX',len([s for s in srcs if s.startswith('apex/')])-1)
finally:d.verify()
