"""Prepare the offline handover for the original workstation. No phone or WSL commands."""
from pathlib import Path
import hashlib, json, re, zipfile, collections
W=Path(__file__).resolve().parent
E=Path('<PROJECT_ROOT>')
S=E/'live-1221-01a2965a-w08'
R=E/'live-1221-01a2965a-r6'
C=R/'install-01/close-v11'
D=E/'live-1221-fc-r5'
O=W.parent/'outputs'
T=S/'handoff'
A='37487d7c-c346-4d02-af34-43bcbcd80cd7'
def txt(p):return p.read_text(encoding='utf-8-sig')
def js(p):return json.loads(txt(p))
def h(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bsha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
    if isinstance(b,str):b=b.encode()
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        with p.open('xb')as f:f.write(b)
    assert p.read_bytes()==b,p
def update(p,expected,new):
    target=new.encode()
    if p.read_bytes()==target:return
    before=p.read_bytes()
    assert bsha(before)==expected,(p,bsha(before))
    put(T/'prior'/p.name,before)
    t=T/('pending-'+p.name)
    put(t,target)
    assert p.read_bytes()==before
    t.replace(p)
    assert p.read_bytes()==target
def old(p):
    backup=T/'prior'/p.name
    return txt(backup if backup.exists() else p)
q=js(E/'queue.json')
assert [(r['id'],r['owner']) for r in q if r['state']=='active']==[('08D','Codex-01a2965a-w08')]
trans=js(S/'b01.transition.json')
assert [p.name for p in S.glob('*.attempt')]==['b01.attempt'] and not list(S.glob('*.receipt.json'))
assert trans['operation']=='b01' and trans['baseBoot']=='K2' and trans['baseVendor']=='V11' and trans['next']=='W01'
assert txt(S/'b01.attempt').split()[1]==trans['candidate']
log=txt(S/'device.log')
assert log.count("Writing 'boot_a'")==1 and log.count('single boot_a write')==1 and 'single vendor_a write' not in log
assert re.search(r"Writing 'boot_a'\s+OKAY",log) and 'rebooted; monitoring 90s'in log
pre=js(C/'site.json')
v11=js(C/'checks.json')
assert pre['readback']and v11['readback'] and pre['services']==17
assert sum(r['samples'] for r in v11['tests'])==9984 and max(r['maxError']for r in v11['tests'])==1
assert {name:sum(r['frames']for r in v11['tests']if r['codec']==name)for name in ['hevc','avc']}=={'hevc':16,'avc':10}
imgs={}
for key,role,label,digest,folder in [
 ('K2','最后已验 boot_a，W01 的回退件','k2',trans['expected'],None),
 ('W01','boot_a 写入工具返回成功，待回读','w01',trans['candidate'],'w01'),
 ('V11','最后已验 vendor_a，本轮未写','v11',trans['vendorSHA'],None),
 ('S03','最后已验 system_a，本轮未写','s03',trans['media'],None),
 ('V12','仅离线候选，未写','v12','aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d','v12e')]:
    row=js(S/folder/'manifest.json') if folder else pre['images'][label]
    file=(S/folder if folder else E)/row['file']
    size=row.get('bytes',row.get('size'))
    assert file.stat().st_size==size and row['sha256']==digest==h(file)
    assert digest in txt(S/'plan.md')
    imgs[key]=dict(file=file.relative_to(E).as_posix(),bytes=size,sha256=digest,status=role)
assert h(S/'w01/control.ko')==h(S/'w01/reverse.ko')=='8b9764993c71ea06d2af9ef87feb073e994e682fbc7f1b19046e7a625dfe3532'
w=js(S/'w01/manifest.json')
assert w['crcCount']==6904 and w['modules']==h(S/'w01/modules.json') and w['ath11k']['sha256']==h(S/'w01/candidate.ko')==h(S/'w01/repeat.ko')
assert js(S/'v12e/manifest.json')['overlay']==h(S/'v12e/wpa_supplicant_overlay.conf')
assert 'PRODUCT_PATCH_DONE'in txt(S/'v12e/build.log') and 'REVERSED_AND_REPEATED'in txt(S/'w01/graph.log')
assert all(a in txt(S/'vintf-init.log').splitlines()for a in ['INIT_OK','COMPATIBLE','VINTF_OK'])
modes=['disabled']+re.findall('temporary nl80211 ([a-z0-9]+) armed',txt(S/'work.log'))
assert modes==['disabled','unicast','disconnect','l3','data','unicastip','icmp','tcp','data']
assert txt(S/'work.log').count('restored WoWLAN is disabled.')==8
files=sorted(S.glob('usbtest-*.json'),key=lambda p:js(p)['stamp'])
assert len(files)==9
observed=[]
for mode,p in zip(modes,files):
    r=js(p)
    a=r['before'];b=r['after'];final=r['final']
    assert r['sameBoot'] and r['usbDetached']and a['usbpower']=='1'and b['usbpower']=='1'
    assert int(b['success'])>int(a['success'])and r['dual']
    if mode=='disabled':
        assert any('DEAUTH_LEAVING'in l for l in r['trace'])and a['adbd']==final['adbd']and r['sameIp']and not r['samePort'] and not r['sameTransport']['ok']
    if mode=='disconnect':assert not r['event']['ok']and r['sameTransport']['ok']and 'rtc'in b['reason']
    if mode=='icmp':assert r['event']['ok']and 'PCIe PME'in b['reason']
    observed.append(dict(time=r['stamp'],file=p.name,sha256=h(p),mode=mode,suspend_s=float(b['duration'].split()[1]),wake=b['reason'],usbPower=True,auto=r.get('auto',False),requested=r['kind'],eventSent='event'in r,event=r.get('event'),eventAt_s=r.get('triggerAt'),sameAdbd=a['adbd']==final['adbd'],sameIp=r['sameIp'],samePort=r['samePort'],oldWirelessAfter=r['sameTransport']['ok'],sameTransport=r['transportUnchanged'],wifiDelta={k:int(final[k])-int(a[k])for k in ['assoc','deauth','fw','changes','success','fail']}))
assert sum(r['requested']=='adb'and not r['eventSent']for r in observed)==6
report=dict(reference=A,timezone='Asia/Shanghai',base='K2 + V11 + S03',lastVerifiedBeforeFlash='2026-12-21T17:07:50+08:00',bootW01=dict(writeToolOK=True,rebootRequested=True,readbackVerified=False,bootVerified=False,rollbackPerformed=False),vendorV12Written=False,images=imgs,oldStackExperiments=observed,externalChecklistOnly={'job_id':'263e0f7d2fe353844f340cf51c794ce1','files':[]})
put(T/'summary.json',json.dumps(report,indent=2,ensure_ascii=False)+'\n')
im='\n\n'.join(f"**{k} · {i['status']}**  \n`{i['file']}`  \n{i['bytes']} B，SHA-256 `{i['sha256']}`"for k,i in imgs.items())
doc=txt(W/'gemini08-template.md').replace('{{IMAGES}}',im).replace('W01，已发送并写入，启动待证。','W01，Fastboot 返回 OKAY，回读和启动待证。')
doc=doc.replace('当时机主不在平板旁，屏幕情况未知。','机主当时不在平板旁，屏幕情况未知。Codex 已按交接要求停止主机监听，未再触碰设备。')
doc=doc.replace('先用实际收据和读回结果更新','本机 `R\\handoff\\summary.json` 记录九轮对照，其中 `eventSent=false` 表示当时没有发出预定刺激。先用实际收据和读回结果更新').replace('`R\\handoff\\summary.json` 汇总此次测量与校验。','')
doc=doc.replace('同名 b01、v01 也曾用于旧 HDR 轮次，务必按目录区分。','同名 b01、v01 也曾用于旧 HDR 轮次，务必按目录区分。原工作机上的完整镜像留在原处。交接 ZIP 只含说明、脱敏证据、补丁和构建参考，不含刷机镜像。')
assert doc.count('```')==2 and '{{' not in doc
put(S/'GEMINI-HANDOFF.md',doc)
put(O/'TB371FC-Gemini-08D.md',doc)
pointer='live-1221-01a2965a-w08/GEMINI-HANDOFF.md'
main=D/'ANTIGRAVITY.md'
s=old(main)
assert s.count('**本次已收尾。**')==1
s=s.split('**本次已收尾。**')[0]
s=s.replace('\n\n**初心第一。**',f'\n\n**先核实启动，再继续 #08D。** [从上次 Gemini 会话 V11 后接手]({ "../"+pointer })。2026-12-21 17:08 已向 boot_a 写过 W01，工具报告成功，但还没有启动与回读收据。V12 未刷，K2 未回退。最后正常基底 K2 + V11 + S03。不要重放旧 b01。\n\n**初心第一。**')
s=s.replace('运行 `.\\NEXT.cmd show`','运行 `.\\NEXT.cmd show` 和 `.\\NEXT.cmd show -Id 08D`')
s+='机主描述为静置后无线调试掉线，普通 Wi-Fi 是否同时掉线不确定。先核当前机器状态，再分别验证关联与原 TLS 连接。只接受原生硬件唤醒，不用保活。后续由 Gemini 接手。\n'
idx=f"""# Gemini 接手索引 · 2026-12-21

**#08D 处于阻塞状态。先查 [V11 后的完整交接](../{pointer})，核实平板启动和 boot_a 回读。** W01 写入工具返回成功，此后无启动确认。V12 只完成了离线构建。旧步骤不能直接重发。

- 工作根 `<PROJECT_ROOT>`。读取 [当前基底和写入警示](../BASELINE.md)，用 `.\\NEXT.cmd show -Id 08D` 查队列。
- [现场对照与镜像索引](../live-1221-01a2965a-w08/handoff/summary.json) 和 [原实装及回退计划](../live-1221-01a2965a-w08/plan.md)。后者是历史操作记录，先确认设备状态。
- [V11 已完成验收](../live-1221-01a2965a-r6/install-01/close-v11/RESULT.md)。这份记录属于 W01 之前，不再从旧 V02 或 HEVC 编码探针开始。
"""
base=E/'BASELINE.md'
bs=old(base).replace('原任务保留在 NEXT #08D。',f'见 [Gemini 接手说明]({pointer})，运行 `.\\NEXT.cmd show -Id 08D`。')
assert bs!=old(base)
task=E/'tasks/tb371fc-08d-wifi-pno/SKILL.md'
ts=old(task).replace('## 交接时的证据',f'## 2026-12-21 接手断点\n\n先看 [V11 后的交接](../../{pointer})。W01 有 Fastboot 写入记录，尚缺启动和回读收据。V12 未写。先核实同机和启动状态，保留 b01.attempt。下述 PNO 条目为早期证据。\n\n## 交接时的证据')
master=E/'MASTER.md'
ms=old(master).replace('机主最新顺序为 #23 内屏 HDR 优先。',f'机主最新指定为 #08D 息屏无线调试掉线，优先确认 W01 写入后的启动状态。见 [Gemini 交接]({pointer})。')
assert ms!=old(master)
update(base,'33c587e08a54fdc2bd23505a83f08bd19524be8dd870b8831ae0bc5aaaa80e02',bs)
update(task,'09b5527639eae8afbd1e092b352b2522cd476eb0df4ea28b6b8cdb7ab1008f66',ts)
update(master,'fd8ba24e2246b039029de3f02475a7e6b842b48e2fdde182dcbe86017bd27354',ms)
update(D/'ANTIGRAVITY-INDEX.md','9adb3d9fb02fe29c3400127a34155e636cb2e29ddb481e0be3847a2f5515ab15',idx)
update(main,'373dca59e1aa7eee70ac1fa23da1f3a9b31ff6ce0ccd9f58125185f3961e041e',s)
for f in [base,task,master,D/'ANTIGRAVITY-INDEX.md',main]:
    assert pointer in txt(f)
    for ln in re.findall(r'\]\(([^)]+\.md)\)',txt(f)):
        if 'GEMINI-HANDOFF' in ln:assert (f.parent/ln).resolve()==(S/'GEMINI-HANDOFF.md').resolve()
print('verified',len(imgs),'local images and',len(files),'experiments. Linked',h(S/'GEMINI-HANDOFF.md')[:16])
