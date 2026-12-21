"""Validate the PD pair, using the verified 10A as integration reference; no device execution."""
from delivery_check import *
from boot_read import parse,cpio
here=Path(__file__).resolve().parent
pd=Path(sys.argv[1]).resolve()/'build'
other=Path(sys.argv[2]).resolve()/'build'
for sub in ('tcpm.ko','pd-pmic/qcom_pmic_tcpm.ko.staged','out/Module.symvers','out/.config','pd-source.id'):
 check((pd/sub).read_bytes()==(other/sub).read_bytes(),sub+' comparison')
for sub in ('out/Module.symvers','out/.config'):
 check((pd/sub).read_bytes()==Path(sub).read_bytes(),sub+' differs from 10A')
tc=pd/'tcpm.ko'
pm=pd/'pd-pmic/qcom_pmic_tcpm.ko.staged'
t=sections(tc);p=sections(pm)
t0=sections('original/lib/modules/tcpm.ko')
p0=sections('change-r1/qcom_pmic_tcpm.ko.staged')
for label,old,new,expected in [('tcpm',t0,t,set()),('qcom_pmic_tcpm',p0,p,{'___ratelimit'})]:
 print(label,'old',bid(old),'new',bid(new),'added',imports(new)-imports(old),'removed',imports(old)-imports(new))
 check(imports(new)-imports(old)==expected and not (imports(old)-imports(new)),'unexpected import delta')
 check(all(versions(new).get(n)==crc for n,crc in versions(old).items()),'version mismatch')
 check(modinfo(new)==modinfo(old),'metadata')
check(bid(t)!=bid(t0) and bid(p)!=bid(p0),'unchanged ID')
row=check_modules(pm,pd=True,tcpm=tc)
boot=here/'images/10A-boot.img'
cmp(boot,'07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da')
meta={'base':digest(boot),'modules':{'lib/modules/qcom_pmic_tcpm.ko':row,'lib/modules/tcpm.ko':{'file':str(tc.resolve()),'sha256':digest(tc),'original':digest('original/lib/modules/tcpm.ko'),'buildid':bid(t)}}}
meta['modules']['lib/modules/qcom_pmic_tcpm.ko']['original']=digest('change-r1/qcom_pmic_tcpm.ko.staged')
Path('10B-verified.json').write_text(json.dumps(meta,indent=2))
print('PASS two reproducible modules. Only 10A kernel, DTB and installed providers permitted.')
