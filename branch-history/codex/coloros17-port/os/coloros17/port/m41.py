"""Disable donor-only NAND swap triggers without touching any live data."""
from pathlib import Path
import json
import shutil
import build as b
from build import cat, check, sha
from audit_apex import entries

SRC = b.ROOT/'out/c17-m4'
DST = b.ROOT/'out/c17-m4.1'
RC = 'etc/init/init.oplus.nandswap.rc'
PROP = 'etc/build.prop'
FLAGS = ['persist.sys.oplus.nandswap.condition','persist.sys.oplus.nandswap',
         'persist.sys.oplus.hybridswap_app_memcg']

def adjust(data):
    check(sha(data).hexdigest()=='d34ed208be5691c763518d829be2da40a6edf1d456bea58231fecf0a5822f5ce','system_ext props')
    for key in FLAGS:
        old = (key+'=true\n').encode()
        check(data.count(old)==1,key)
        data = data.replace(old,(key+'=false\n').encode())
    return data

def stage():
    report = json.loads((b.ROOT/'evidence/m4/BUILD.json').read_text())
    images = {k:Path(v) for k,v in json.loads((SRC/'stage.json').read_text())['images'].items()}
    check(list(images)==['system','vendor','system_ext','product'],'partition order')
    for key,path in images.items():
        b.lock(path,report['partitions'][key+'_a']['sha256'])
    boot = b.lock(SRC/'boot_a.img',report['outputs']['boot_a.img'])
    rc = cat(images['product'],RC)
    check(sha(rc).hexdigest()=='f58dfc72bdfe9c9dc64e1ff3f11bef6fbfa92d293ac9155b559aedbdc6089d4b','product rc')
    props = adjust(cat(images['system_ext'],PROP))
    b.OUT = DST
    DST.mkdir()
    shutil.copyfile(boot,DST/'boot_a.img')
    print('product',flush=True)
    images['product'] = b.overlay(images['product'],{RC:b'# TB371FC: no donor hybridswap block device or NAND swap init actions.\n'})
    print('system_ext',flush=True)
    images['system_ext'] = b.overlay(images['system_ext'],{PROP:props},{PROP:0o600})
    (DST/'stage.json').write_text(json.dumps(dict(inputs=b.inputs,images={k:str(v) for k,v in images.items()}),indent=2))

def finish():
    b.OUT = DST
    state = json.loads((DST/'stage.json').read_text())
    b.inputs.update(state['inputs'])
    images = {k:Path(v) for k,v in state['images'].items()}
    report = json.loads((b.ROOT/'evidence/m4/BUILD.json').read_text())
    check(b.digest(DST/'boot_a.img')==report['outputs']['boot_a.img'],'boot')
    evidence = b.ROOT/'evidence/m4'
    device = json.loads((evidence/'vintf-device.json').read_text())
    jni = json.loads((evidence/'vintf-jni.json').read_text())
    check(device['xml']==jni['xml'],'VINTF runs disagree')
    for part in ('product','system_ext'):
        files = set()
        for directory in ('etc/vintf','etc/vintf/manifest'):
            for item in entries(images[part],directory):
                if item!='manifest':
                    files.add(part+'/'+directory+'/'+item)
        check(files=={n for n in device['xml'] if n.startswith(part+'/')},part+' VINTF inventory')
        for path in files:
            check(sha(cat(images[part],path.split('/',1)[1])).hexdigest()==device['xml'][path],path)
        for name in entries(images[part],'etc/init'):
            if name.endswith('.rc'):
                data=cat(images[part],'etc/init/'+name)
                check(b'/dev/block/by-name/hybridswap' not in data and b'/data/nandswap' not in data
                      and b'/product/bin/init.oplus.nandswap.sh' not in data,name)
    apex = json.loads((evidence/'apex.json').read_text())
    for entry in apex['apex'].values():
        if entry['partition'] in ('product','system_ext'):
            check(sha(cat(images[entry['partition']],entry['path'])).hexdigest()==entry['sha256'],entry['path'])
    parent = json.loads((b.ROOT/'evidence/m3/BUILD.json').read_text())
    for k,path in b.POLICY_PATHS:
        if k in ('product','system_ext'):
            check(sha(cat(images[k],path)).hexdigest()==parent['identical_m2_policy_inputs'][path],path)
    layout = b.pack(images)
    b.verify(layout)
    hashes = {name:b.digest(DST/name) for name in ['boot_a.img','super.img','product.img','system_ext.img']}
    result = dict(device='TB371FC',slot='a',status='BUILD_ONLY',flashable=False,boot_test='UNKNOWN',
                  parent='evidence/m4/BUILD.json',parent_sha256=b.digest(evidence/'BUILD.json'),
                  inputs=b.inputs,outputs=hashes,partitions=layout,kernel_sha256=report['kernel_sha256'],
                  scripts={p:b.digest(b.ROOT/p) for p in ('build.py','m41.py')},disabled_defaults=FLAGS,
                  xml_matches_m4=len(device['xml']),m4_runtime=device['status'],m4_jni=jni['status'],
                  limitation='AVB 0.0 vs 1.0 on current LOS host. No C17 boot, decryption or APEX activation test.')
    (DST/'BUILD.json').write_text(json.dumps(result,indent=2)+'\n')
    (DST/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k,v in hashes.items()))
    print(hashes)

if __name__=='__main__':
    stage()
    finish()
