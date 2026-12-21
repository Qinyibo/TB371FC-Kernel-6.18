from pathlib import Path
import json,zipfile,hashlib,re
W=Path(__file__).resolve().parent
E=Path('<PROJECT_ROOT>')
S=E/'live-1221-01a2965a-w08'
C=E/'live-1221-01a2965a-r6/install-01/close-v11'
D=E/'live-1221-fc-r5'
T=S/'handoff'
O=W.parent/'outputs'
def j(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b).hexdigest()
def check(f,b):
    f.parent.mkdir(parents=True,exist_ok=True)
    if not f.exists():
        with f.open('xb')as dest:dest.write(b)
    assert f.read_bytes()==b
queue=j(E/'queue.json')
assert [(r['id'],r['owner'])for r in queue if r['state']=='active']==[('08D','Codex-01a2965a-w08')]
master=E/'MASTER.md'
m=master.read_bytes()
before='机主已交办 #23 的 boot_a、vendor_a 刷写、复测及对应回退，领取者直接执行。保持当前 A 槽、MEDIA32、其他分区与用户数据。'.encode()
after='现场领取者在机主最新交办的范围内直接执行。#08D 的 W01 写后状态待核，上一已验组合为 K2、V11、S03。保持 A 槽、其他分区与用户数据。'.encode()
if before in m:
    assert m.count(before)==1 and b'GEMINI-HANDOFF.md'in m
    tmp=T/'master.tmp'
    check(tmp,m.replace(before,after))
    assert master.read_bytes()==m
    tmp.replace(master)
assert after in master.read_bytes()
summary=j(T/'summary.json')
assert len(summary['oldStackExperiments'])==9 and not summary['bootW01']['readbackVerified']
content={'GEMINI-HANDOFF.md':S/'GEMINI-HANDOFF.md','summary.json':T/'summary.json','V11/RESULT.md':C/'RESULT.md','V11/checks.json':C/'checks.json'}
for rel in ['w01/0000-retain-wr01.patch','w01/0001-ath11k-wake.patch','w01/0002-wakeup-source-binding.patch','w01/wifi-wakeup.dtsi','w01/manifest.json','w01/modules.json','v12e/0003-tb371fc-wowlan.patch','v12e/wpa_supplicant_overlay.conf','v12e/manifest.json']:
    content[rel]=S/rel
for n in ['stage.py','wake.py','build.sh','pack.py','vendor.py','vendor.sh','vintf.sh','inside.sh']:
    f=W/'w08'/n
    check(T/'build-reference'/n,f.read_bytes())
    content['build-reference/'+n]=T/'build-reference'/n
for sub in ['0000-retain-wr01.patch','0001-ath11k-wake.patch','0002-wakeup-source-binding.patch','wifi-wakeup.dtsi']:
    assert (W/'w08'/sub).read_bytes()==(S/'w01'/sub).read_bytes()
assert (W/'w08/wpa_supplicant_overlay.conf').read_bytes()==(S/'v12e/wpa_supplicant_overlay.conf').read_bytes()
for n in ['wifi8.py','idle8.py','cmp8.py','site8.py','install8.py','plan8.py','pending8.py','discover8.py','wait8.py']:
    check(T/'old-host-tools'/n,(W/n).read_bytes())
facts=[]
for key,source,terms in [('V11',C/'checks.json',[]),('w01',S/'w01/graph.log',['WR01_EXACT','REVERSED_AND_REPEATED']),('v12e',S/'v12e/build.log',['TREE 698','VENDOR_DONE','PRODUCT_PATCH_DONE']),('init',S/'vintf-init.log',['INIT_OK','COMPATIBLE','VINTF_OK']),('flash',S/'device.log',["Sending 'boot_a'", "Writing 'boot_a'", 'single boot_a write','rebooted; monitoring 90s'])]:
    lines=source.read_text(encoding='utf-8-sig').splitlines()
    assert all(any(t in x for x in lines)for t in terms)
    facts.extend([key+'  '+x.strip() for x in lines if any(t in x for t in terms) and len(x)<230])
facts+=['b01   reboot confirmation unavailable; no b01.receipt.json at handoff','v01   no vendor write attempted during #08D']
assert not list(S.glob('*.receipt.json')) and sorted(f.name for f in S.glob('*.attempt'))==['b01.attempt']
check(T/'gates.txt',('\n'.join(facts)+'\n').encode())
content['gates.txt']=T/'gates.txt'
check(T/'README.md',('''# 使用说明

先看 GEMINI-HANDOFF.md 的启动状态。summary.json 有 9 轮对照和 5 份本机镜像的精确长度及 SHA-256，gates.txt 是校验和写入节选。V11 的验收发生在 W01 之前。w01 是内核候选资料，v12e 是尚未刷入的配置。此包不带可刷镜像、原始日志、设备密钥或自动刷机入口。

build-reference 记录原台式机构建方法，使用原 WSL、工作区、原始源文件和已核准的工具链，不能从 ZIP 根目录直接编译。0000 用于复现 WR01，只对缺少它的匹配树应用一次。0001 是实际模块变更，0002 是绑定说明，wifi-wakeup.dtsi 作为同一精确 DTB 的源码片段。0003 是 V12 的产品配置。原构建输出目录保留，复建用新目录。

项目根的 live-1221-01a2965a-w08/handoff/old-host-tools 仅供本机审阅，旧会话 Owner、依赖及操作号属于历史。先看现场再使用新一轮命令。'''+ '\n').encode())
content['README.md']=T/'README.md'
hashes={}
for k,p in content.items():
    b=p.read_bytes()
    assert b'\0'not in b and b'PRIVATE KEY'not in b and b'bootTag'not in b
    b.decode('utf8')
    assert not re.search(rb'(?:[a-fA-F0-9]{2}:){5}[a-fA-F0-9]{2}',b),k
    hashes[k]=sha(b)
sums=''.join(f'{v}  {k}\n'for k,v in sorted(hashes.items())).encode()
check(T/'SHA256SUMS',sums)
zpath=O/'TB371FC-Gemini-08D.zip'
if not zpath.exists():
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED)as z:
        for k,f in content.items():z.write(f,k)
        z.writestr('SHA256SUMS',sums)
with zipfile.ZipFile(zpath)as z:
    assert z.testzip()is None and z.read('SHA256SUMS')==sums and len(z.namelist())==len(content)+1
    for k,v in hashes.items():assert sha(z.read(k))==v
    assert z.read('GEMINI-HANDOFF.md')==(O/'TB371FC-Gemini-08D.md').read_bytes()
check(S/'TB371FC-Gemini-08D.zip',zpath.read_bytes())
print('archive verified',len(content),zpath.stat().st_size,sha(zpath.read_bytes()))
