"""Layer the device and framework VINTF changes on verified M2 artifacts."""
import json
from pathlib import Path
import shutil
import build as b
import vintf

def main():
    src = b.ROOT/'out/c17-m2'
    dst = b.ROOT/'out/c17-m3'
    report = json.loads((b.ROOT/'evidence/m2/BUILD.json').read_text())
    b.check(report['strict_policy']['exit']==0,'unvalidated parent')
    images = {'product':b.A/'coloros17-audit/partitions/product.img'}
    for key in ['system','vendor','system_ext']:
        images[key] = src/(key+'.img')
    for key,path in images.items():
        b.lock(path,report['partitions'][key+'_a']['sha256'])
    for name in ['boot_a.img','policy/trial.bin']:
        b.lock(src/name,report['outputs'][name])
    before = vintf.audit(images)
    b.check(before['missing_required']==[vintf.SCHED] and not before['policy_supported'],'unexpected baseline')
    device,framework = vintf.changes(images)
    dst.mkdir()
    b.OUT = dst
    shutil.copyfile(src/'boot_a.img',dst/'boot_a.img')
    original = dict(images)
    for key,path,data in [('vendor',vintf.DEVICE,device),('system',vintf.FRAMEWORK,framework)]:
        print('Updating',key,flush=True)
        images[key] = b.overlay(images[key],{path:data})
    after = vintf.audit(images)
    b.check(not after['missing_required'] and after['policy_supported'],'device requirements')
    b.check(len(after['interfaces'])==7 and sum(not r['optional'] for r in after['interfaces'])==6,'HAL count')
    (dst/'vintf.json').write_text(json.dumps(dict(before=before,after=after),indent=2)+'\n')
    cil = {}
    for key,path in b.POLICY_PATHS:
        data = b.cat(images[key],path)
        b.check(data==b.cat(original[key],path)==(src/'policy'/Path(path).name).read_bytes(),path)
        cil[path] = b.sha(data).hexdigest()
    for key,path in [('vendor','fstab0'),('system','system/etc/init/init.tb371fc-ufs.rc'),
                     ('system','system/apex/com.android.vndk.v30.apex')]:
        b.check(b.cat(images[key],path)==b.cat(original[key],path),path)
    ordered = {key:images[key] for key in ['system','vendor','system_ext','product']}
    (dst/'stage.json').write_text(json.dumps({'images':{k:str(v) for k,v in ordered.items()}},indent=2))
    layout = b.pack(ordered)
    b.verify(layout)
    hashes = {name:b.digest(dst/name) for name in ['boot_a.img','super.img','vendor.img','system.img','vintf.json']}
    result = dict(device='TB371FC',slot='a',status='BUILD_ONLY',flashable=False,hardware_test='UNKNOWN',
                  parent='evidence/m2/BUILD.json',parent_sha256=b.digest(b.ROOT/'evidence/m2/BUILD.json'),
                  scripts={p:b.digest(b.ROOT/p) for p in ('build.py','vintf.py','m3.py')},
                  inputs=b.inputs,outputs=hashes,partitions=layout,identical_m2_policy_inputs=cil,
                  m2_policy_sha256=report['outputs']['policy/trial.bin'],kernel_sha256=report['kernel_sha256'],
                  checkvintf='NOT_RUN',scheduler='optional, no HIDL provider')
    (dst/'BUILD.json').write_text(json.dumps(result,indent=2)+'\n')
    (dst/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k,v in hashes.items()))
    print(hashes)

if __name__=='__main__':
    main()
