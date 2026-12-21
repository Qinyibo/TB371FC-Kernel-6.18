"""Generate one-at-a-time compile-time intent probes against the verified device config."""
from diff_core import *
import shutil
targets=dict(raw['board']);targets.update(raw['a16'])
for k in keys:
 if val(L,k)=='n' and any(val(eff[p],k) in ('y','m') for p in ('six','android','gki')):
  if k not in targets:targets[k]=next(val(eff[p],k) for p in ('six','android','gki') if val(eff[p],k) in ('y','m'))
extra={'NR_CPUS':'8','NUMA':'n','HIBERNATION':'n','PM_WAKELOCKS_GC':'y','MODULE_SIG':'y','CFI':'y','INIT_ON_ALLOC_DEFAULT_ON':'y','SHADOW_CALL_STACK':'y','QCOM_GDSC':'m','QCOM_GDSC_DEFAULT':'n'}
extra.pop('QCOM_GDSC_DEFAULT')
for k,v in extra.items():targets.setdefault(k,v)
assert all(re.fullmatch(r'[A-Z0-9_]+',k) for k in targets)
td=q/'probe-inputs';td.mkdir(exist_ok=True)
def update(base,probes,p):
 lines=base.splitlines()
 out=[s for s in lines if not (m:=re.match('^(?:# )?CONFIG_([a-zA-Z0-9_]+)(?:=| is not set)',s)) or m[1] not in probes]
 for k,v in probes.items():out.append('CONFIG_'+k+'='+v if v!='n' else '# CONFIG_'+k+' is not set')
 p.write_bytes(('\n'.join(out)+'\n').encode())
base=(q/'installed.config').read_text()
for k,v in targets.items():update(base,{k:v},td/(k+'.input'))
update(base,{'HARDENED_USERCOPY':'y','FORTIFY_SOURCE':'y','RANDOMIZE_BASE':'y','DEVMEM':'n'},td/'case-hardening.input')
update(base,{'DEFAULT_SECURITY_SELINUX':'y','DEFAULT_SECURITY_DAC':'n','LSM':'"landlock,selinux,ipe,bpf"'},td/'case-lsm.input')
update(base,{'SCSI_UFS_CRYPTO':'y','QCOM_INLINE_CRYPTO_ENGINE':'y'},td/'case-ufs.input')
update(base,{'NR_CPUS':'8','NUMA':'n'},td/'case-cpus.input')
update(base,{'PM_USERSPACE_AUTOSLEEP':'y','PM_WAKELOCKS':'y','PM_WAKELOCKS_LIMIT':'0','PM_WAKELOCKS_GC':'n'},td/'case-autosleep.input')
shutil.copy(q/'installed.config',td/'control.input')
shutil.copy(q/'ack-gki.request',td/'ack-gki.input')
for i in ('six','android','gki'):
 shutil.copy(r/(i+'.request'),td/('control-'+i+'.input'))
(q/'probe-requests.json').write_text(json.dumps(targets,indent=1))
print(len(targets),'individual probes;',len(list(td.glob('*.input'))),'including cases/controls')
