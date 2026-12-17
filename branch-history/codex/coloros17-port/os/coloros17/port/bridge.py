"""Build C17 policy inputs for the pinned TB371FC vendor. Never edit original images."""
from pathlib import Path
import hashlib
import json
import re

LOCK = {
    'plat_pub_versioned.cil':'71c0e197646e50282441215582ad252a660f5a36a78b3bdc53e4b1515e578e20',
    'plat_sepolicy.cil':'eb483c77e1db80a3b9f3437f7fa7f7c893daf47c348cb59631a949b9fa3c57d8',
    'vendor_sepolicy.cil':'faf80ff8638049c25f3db7f1230f0080cfd0c9d8630fc16f3cbde756ab8e0af2',
    'system_ext_sepolicy.cil':'cccb69a1aba8f2ff50b5d25fb6b9d4935918fc7e1d0926e5fc489150e62b9bb6',
    'product_sepolicy.cil':'e1f4c32e1809a60e6a2bf2eb9c1af2c83efd3be45fda87e740f46df817e9d916',
    '30.0.cil':'cce8ac9873128c2138b38772e0ea5ce097f98d7e1efba3ecc5a6c1b52288aa74',
    '30.0.compat.cil':'2b40198379e1bb65ca2af156b25562381273144d94c5ae223b5ed9905d7437cc'
}

def adapt(files):
    lines = {}
    for name,expected in LOCK.items():
        if hashlib.sha256(files[name]).hexdigest()!=expected:
            raise ValueError(name)
        lines[name] = files[name].decode().splitlines()
    edits = []
    def change(name,number,old,new,reason):
        target = lines[name+'.cil']
        source = target[number-1]
        if source.count(old)!=1 or not source.startswith('(allow '):
            raise ValueError((name,number,source))
        target[number-1] = source.replace(old,new)
        edits.append(dict(file=name,line=number,before=source,after=target[number-1],reason=reason))

    # Use C17 platform rules. Import the old public symbol declarations and
    # versioned expressions referenced by the vendor, not a second platform.
    pub = lines['plat_pub_versioned.cil']
    allowed = {'(type','(roletype','(typeattribute','(expandtypeattribute'}
    pub[:] = [line for line in pub if line.split()[0] in allowed or
              (line.startswith('(typeattributeset ') and line.split()[1].endswith('_30_0'))]
    # Old debugfs and app MLS exceptions conflict with C17 isolation.
    compat = lines['30.0.compat.cil']
    compat[:] = [line for line in compat if line.startswith(('(typeattribute ','(typeattributeset debugfs_', '(typeattributeset vendordomain '))]
    mapping = lines['30.0.cil']
    i = mapping.index('(typeattributeset oemfs_30_0 (bootanim_oem_file oemfs))')
    mapping[i] = '(typeattributeset oemfs_30_0 (oemfs))'
    # C17 health server BPF operations are only for its charger domain.
    for n in (36702,36707,36712):
        change('plat_sepolicy',n,'hal_health_server ','charger_vendor ','exclude non-BPF TB371FC health HAL')
    change('system_ext_sepolicy',27084,'(add find)','(find)','keystore owns registration')
    vendor = lines['vendor_sepolicy.cil']
    for n in (2983,2984,3103,3104,3127,3128,4965,4975,4273,4732,4733,5066,5132,6061,6100,6219,6992,7359,8684):
        target = vendor[n-1].split()[2]
        if not target.endswith('_30_0'):
            raise ValueError(target)
        change('vendor_sepolicy',n,' '+target+' ',' '+target[:-5]+' ','avoid userdir, proc_bpf and bootanim expansions')
    for n,why in {3218:'system_app cannot set a restricted vendor property',2778:'automotive CAN',2995:'service label is not a Binder process',
                  2996:'service label is not a Binder process',4545:'IMS reading internal properties',
                  7066:'process label is not a directory',7893:'QESD protected service exposed to untrusted apps',
                  8318:'debugfs access from system_app',8753:'priv_app reading vendor default properties'}.items():
        change('vendor_sepolicy',n,vendor[n-1],'',why)
    # Classify private vendor properties that were previously unowned. Two
    # documented cross-partition readers require restricted properties.
    private = 'vendor_face3d_producer_prop vendor_factory_prop vendor_goodix_default_prop'
    shared = 'vendor_dolbyvision_prop vendor_nvram_rolenovo_prop'
    vendor.extend([f'(typeattributeset vendor_property_type ({private} {shared}))',
                   f'(typeattributeset vendor_internal_property_type ({private}))',
                   f'(typeattributeset vendor_restricted_property_type ({shared}))'])
    result = {name:('\n'.join(body)+'\n').encode() for name,body in lines.items()}
    for name,data in result.items():
        if name!='plat_pub_versioned.cil':
            assertions = lambda b: re.findall(rb'^\(neverallow.*$',b,re.M)
            if assertions(files[name])!=assertions(data):
                raise ValueError(name+' assertion drift')
    return result,edits

if __name__=='__main__':
    src = Path('out/c17-m1/policy')
    dst = Path('out/lab/bridge')
    dst.mkdir(exist_ok=True,parents=True)
    result,edits = adapt({k:(src/k).read_bytes() for k in LOCK})
    for name,data in result.items():
        (dst/name).write_bytes(data)
    (dst/'edits.json').write_text(json.dumps(edits,indent=2)+'\n')
