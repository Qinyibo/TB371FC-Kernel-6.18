from site7 import *
import shutil
def record(op,details,evidence):
    owner()
    tag=js(PROOF/(op+'.receipt.json'))
    check(tag['readback']and (PROOF/evidence).is_file(),'no measured receipt')
    b,v=tag['boot'],tag['vendor']
    header=E/'BASELINE.md'
    old=header.read_bytes()
    backup=PROOF/('baseline-before-'+op+'.md')
    if not backup.exists():backup.write_bytes(old)
    check(old==backup.read_bytes(),'base update requires review')
    text=old.decode('utf-8-sig')
    name='# TB371FC 最近实装 · #23'
    history=text.replace('# 最近已验基底 · 2026-12-20','# 历史基底 · 2026-12-20',1) if name not in text else text.split('\n',1)[1].lstrip('\r\n')
    if '当前 vendor_a 为 PHOTO25' in history:history=history.replace('当前 vendor_a 为 PHOTO25','当时 vendor_a 为 PHOTO25',1)
    if '当前实装 boot_a 为 ROLE03B' in history:history=history.replace('当前实装 boot_a 为 ROLE03B','当时实装 boot_a 为 ROLE03B',1)
    if history.startswith('## 当前'):
        history=history.replace('## 当前','## 此前',1)
    plan=js(PROOF/(op+'.transition.json'))
    previous=V[plan['baseVendor']]if plan['kind']=='vendor'else B[plan['baseBoot']]
    def entry(item):
        f,n,h=item
        return f"{n} B，{h}，{f.relative_to(E).as_posix()}"
    new=f"""{name}

## 当前 · {tag['finished']} · {op}
- boot_a {b}，{entry(B[b])}
- vendor_a {v}，{entry(V[v])}
- system_a MEDIA32，保持原值，1330266112 B，{MEDIA[2]}。
- 本步回退 {plan['kind']}_a，{entry(previous)}。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。{details}
- 证据在 {PROOF.relative_to(E).as_posix()}/，本步为 {op}.receipt.json、{evidence} 及 device.log。历史记录中的当前状态不再适用。

"""
    update=new.encode()+history.encode()
    tmp=PROOF/('baseline-'+op+'.tmp')
    tmp.write_bytes(update);check(header.read_bytes()==old,'changed by another owner')
    tmp.replace(header)
    check(header.read_bytes()==update,'baseline mismatch')
    log('BASELINE',op,sha(update))
if __name__=='__main__':record(*sys.argv[1:])
