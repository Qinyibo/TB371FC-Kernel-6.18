from site7 import *
import shutil
owner()
stash=PROOF/'before-handoff'
stash.mkdir(exist_ok=True)
def edit(path,expected,changes):
    orig=path.read_bytes()
    text=orig.decode('utf-8')
    for a,b in changes:
        if a=='*':text=b
        else:
            assert text.count(a)==1,(path.name,a[:40],text.count(a))
            text=text.replace(a,b)
    new=text.encode()
    old=stash/path.name
    if old.exists() and orig==new: return
    if old.exists() and hashfile(old)==expected and old.read_bytes()!=orig:
        if orig==new:return
    assert sha(orig)==expected,(path.name,sha(orig))
    if old.exists():assert orig==old.read_bytes()
    else:old.write_bytes(orig)
    pending=stash/(path.name+'.tmp')
    pending.write_bytes(new)
    assert path.read_bytes()==orig
    pending.replace(path)
    assert path.read_bytes()==new
    print('UPDATED',path.name,sha(new)[:12])
def change(path,expected,fn):
    p=stash/path.name
    baseline=p.read_bytes() if p.is_file() else path.read_bytes()
    assert sha(baseline)==expected
    updated=fn(baseline.decode())
    edit(path,expected,[('*',updated)])
def rep(s,a,b,n=1):
    assert s.count(a)==n,(a[:35],s.count(a))
    return s.replace(a,b)
def line(s,starts,new):
    x,=[x for x in s.splitlines() if x.startswith(starts)]
    return rep(s,x,new)
def master(s):
    s=rep(s,'禁止绕过占用修改或刷机。','由当前领取者独占设备和构建图。')
    s=rep(s,'claim -Id 10A -Owner Codex-unique','claim -Id 23 -Owner AG-unique')
    s=line(s,'机主确认两份第一梯队','机主最新顺序为 #23 内屏 HDR 优先。实测首错，修原生组件，单变量增量编译，核验后立即刷机验收。两轮没有新证据就换定位方法。#47 真实投屏等机主方便时再验。充电专题维持暂停。其余按队列和最新指示推进。')
    s=line(s,'- 当前实装以','- 实装以 BASELINE.md 和现场为准。机主已交办 #23 的 boot_a、vendor_a 刷写、复测及对应回退，领取者直接执行。保持当前 A 槽、MEDIA32、其他分区与用户数据。核实目标、镜像哈希及回退件后单独刷写，回读并确认实际生效。FS48 第 146 段已修复并复测通过，提交 c5756ff。沿用已验修复。')
    s=rep(s,'刷写前由 Codex 按 BASELINE.md 在本机核验，不要求外部复核。','现场执行人按 BASELINE.md 在本机核验。')
    return s
def base(s):
    s=rep(s,'system_a MEDIA32，只读，','system_a MEDIA32，保持原值，',2)
    s=rep(s,'仅按实机状态和当次授权使用。单变量、单分区，异常不自动重刷。','单变量、单分区，出现异常先核真实状态。',2)
    s=rep(s,'当前 boot_a 见下方实装记录。','当前状态见文件开头。')
    s=rep(s,'后续候选不得覆盖此修复，旧 10B-boot.img 仍是边沿触发，禁止直接刷。','后续基底保留高电平修复。旧 10B-boot.img 仍为边沿触发。')
    s=rep(s,'system_a.img。禁止写入。','system_a.img。作为 MEDIA32 回读基准。')
    s=rep(s,'由 Codex 在本机逐项核验，符合最新授权才可操作。','本轮 #23 的 boot_a、vendor_a 由现场领取者核验后直接刷写和复测。')
    s=rep(s,'禁止半包写入。','')
    s=rep(s,'异常 90 秒窗口保留现场，禁止自动重刷。','异常时保留 90 秒现场，先查实际回读再决定恢复动作。')
    s=rep(s,'旧脚本只能审阅，不能当作本轮授权。','以本次实装计划和当前授权为准。')
    return s
def prev(s):
    s=line(s,'# TB371FC 今夜','# TB371FC 历史专项记录')
    s=line(s,'原机为','原机为联想小新 Pad Pro 12.7 2023，spinel / SM8250-AC / Adreno 650。本文记录早期复现与方法。当前从 `live-1221-fc-r5\ANTIGRAVITY.md` 进入，优先 #23，实装与回退见 `BASELINE.md`。')
    s=line(s,'5. 先只读核对','5. 本轮 #23 由接手人按 BASELINE.md 实测，核对镜像和回退后直接分步刷写 boot_a、vendor_a，立即验收。')
    s=rep(s,'## 第一优先，汽水音乐横屏冷启动','## 早期专项 · 汽水音乐横屏冷启动')
    s=rep(s,'## 第二优先，#17 图形能力与 #23 原生显示、HDR','## #17 图形能力与 #23 原生显示、HDR 早期现场')
    s=rep(s,'| 分区 | 当前基底 |','| 分区 | 当时基底 |')
    s=rep(s,'MEDIA32，只读','MEDIA32，回读基准')
    s=line(s,'5. 独立编译 boot-dither','5. boot-dither-01.img 是 ROLE03B 上的独立对照。后续在当前已验 AB30 基底合入抖动，增量编译、核验、实装和复测，回退到本步前的镜像。')
    return s
def task(s):
    s=rep(s,'原厂可用。当前内屏实测 SDR，解码和元数据阶段已有成功记录。','2026-12-21 B01。TU03 已实装，26 次回读通过。AB30 已实装，8 个平面支持 10 位 RGB，31 号 sRGB 主层实际扫出 AB30。PQ、HLG 仍为 AB24 SDR。')
    s=rep(s,'从 P010、Mapper、HWC 色彩声明、DRM 属性到面板逐层检查第一个丢失环节。','保持 AB30，从 TU03 到 TU03-HWC01 单换合成器，核验后实装。先测 PQ / HLG 的客户端目标及 SDR 切回，再验实际面板输出。见 [现场索引](../../live-1221-fc-r5/ANTIGRAVITY-INDEX.md) 和 [B01 实测](../../live-1221-01a2965a-r6/install-01/b01-kms.json)。')
    s=rep(s,'若缺现场或授权，记录条件并挂起。','遇阻记录具体条件，继续推进同链路独立项。')
    return s
def intro(s):
    s=rep(s,'# #23 · TU03 接续','# #23 · TU03 构建记录')
    s=rep(s,'未写分区，保持 ROLE03B、PHOTO25、MEDIA32。实装仍为 AB24、SDR。','打包时为 ROLE03B、PHOTO25、MEDIA32。此后已实装 AB30 和 TU03。当前见 BASELINE.md 和 install-01/b01-kms.json。')
    s=rep(s,'旧服务、驱动、启动分区未被替换。','上述记录属于实装前的隔离测试。')
    s=line(s,'- 下一步须','- 直接接续 V02，保持 AB30，核验后实装 TU03-HWC01，验证 10 位 sRGB 协商及返回。PQ/HLG 映射与帧缓冲精度、面板 HDR 直出分别验收。')
    return s
def hdr(s):
    s=line(s,'当前实装','实装和逐步回退见 `BASELINE.md`。本轮由现场接手人优先推进 #23，核验后直接实装。')
    s=rep(s,'保留随时回滚到 BC12/UG35 的能力','每步保留对应回退镜像')
    s=rep(s,'（失败随时切回 **BC12**）','（从当前已验 boot 增量构建并保留原镜像）')
    s=rep(s,'（失败随时切回 **UG35**）','（回退到本步之前的 vendor）')
    s=rep(s,'保持 `system_a`（MEDIA32）只读；','以 `BASELINE.md` 记录的 MEDIA32 为当前核对基准。')
    return s
def text(f):return (W/f).read_text(encoding='utf8')
change(E/'MASTER.md','3ee53914901e78bb89444dd65b8d7307c6079f85d78ba0d4ed8edab17703f26a',master)
change(E/'BASELINE.md','355ded1327ce555e406ddcfd85adba0f0c96f92c1da39f2aa077d20dd743eda3',base)
change(OLD/'NEXT-SESSION.md','2bafa477230ac81e5d7d01f7a320d99b99798ead3afd31b7f52e6a5959a0ccf8',prev)
change(E/'tasks/tb371fc-23-hdr-output/SKILL.md','922cc5eceb63f6a6b33203dedcce8fa603f6449714eb1400d5d1c4efa9c470ca',task)
change(ROOT/'TU03.md','d2c0465f5681098d8e3cec79a18ecd56444c04a2c9e82fc6957d438a61715c1e',intro)
change(E/'NATIVE-HDR-AUDIO-MASTERPLAN.md',sys.argv[1],hdr)
change(R/'ANTIGRAVITY-INDEX.md','70052f78e678d55cc816c84fdb94b8bb7637298d424cf415c14529fd85692fb0',lambda s:text('ag-index.md'))
change(R/'ANTIGRAVITY.md','0999db3a952ecea3481487ff9ef710537beab32a12170955eeb4a361f4acb98c',lambda s:text('ag-entry.md'))
p=PROOF/'plan.md'
backup=stash/p.name
if not backup.exists():
    assert hashfile(p)=='7191c356ff07ef256cf69e526309a8fa382ad7a89f1d9857ab03319adf069b27'
    shutil.copyfile(p,backup)
s=text('make-plan7.txt')
compile(s,'plan7.py','exec')
(W/'plan7.py').write_bytes(s.encode())
import plan7
