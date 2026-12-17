"""Check mount_all and imports in the M3 candidate's unpacked partitions."""
from build import ROOT, erofs, cat, check
from pathlib import Path
import json
import re

OUT = ROOT/'out/c17-m3'
state = json.loads((OUT/'stage.json').read_text())
report = {'rc_count':0,'mounts':[],'hardware_imports':[]}
vendor_props = cat(Path(state['images']['vendor']),'default.prop').decode()
zygote = re.findall(r'^ro.zygote=(\S+)$',vendor_props,re.M)
check(zygote==['zygote64_32'],'vendor zygote mode')
report['zygote'] = zygote[0]
env = cat(Path(state['images']['system']),'init.environ.rc').decode()
check(not re.search(r'^\s*(import|mount_all)\s',env,re.M),'inspect init.environ.rc')
imports = {'/init.environ.rc':[]}
for part,path in state['images'].items():
    image = Path(path)
    prefix = 'system/' if part=='system' else ''
    for directory in ['etc/init']+(['etc/init/hw'] if part in ['system','vendor'] else []):
        listing = erofs('dump','--ls','--path=/'+prefix+directory,image)
        for name in re.findall(rb'^\s*\d+\s+1\s+(\S+\.rc)$',listing,re.M):
            file = prefix+directory+'/'+name.decode()
            data = cat(image,file).decode(errors='replace')
            key = '/'+part+'/'+directory+'/'+name.decode()
            imports[key] = []
            report['rc_count'] += 1
            for i,line in enumerate(data.splitlines(),1):
                line = line.strip()
                where = f'{key}:{i}'
                if line.startswith('import '):
                    target = line.split()[1].replace('${ro.hardware}','tb371fc').replace('${ro.zygote}',zygote[0])
                    imports[key].append(target)
                if line.startswith('mount_all '):
                    report['mounts'].append([where,line])
                if line.startswith('import ') and 'ro.hardware' in line:
                    report['hardware_imports'].append([where,line])
# init scans the top level of each etc/init, not the hw subdirectory.
pending = [k for k in imports if '/hw/' not in k]+['/system/etc/init/hw/init.rc']
seen = set()
while pending:
    key = pending.pop()
    if key in seen:
        continue
    seen.add(key)
    pending.extend(imports.get(key,[]))
report['resolved_hw'] = sorted(k for k in seen if '/hw/' in k and k in imports)
report['unresolved_imports'] = sorted(seen-set(imports))
report['active_late'] = [m for m in report['mounts'] if '--late' in m[1] and m[0].split(':')[0] in seen]
(OUT/'init.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
check([m[1] for m in report['active_late']]==['mount_all /vendor/fstab0 --late'],'check late mounts')
