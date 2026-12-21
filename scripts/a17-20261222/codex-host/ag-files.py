from site7 import *
from collections import Counter
q=js(E/'queue.json')
live=next(r for r in q if r['id']=='23')
if sys.argv[1]=='prepare':
    owner()
    assert live['state']=='active'
else:
    assert live['state']=='ready' and not any(r['state']=='active' or r['owner'] for r in q)
    assert live['evidence']=='live-1221-fc-r5/ANTIGRAVITY-INDEX.md'
byid={r['id']:r for r in q}
states={'ready':'下一项','blocked':'有阻塞','human':'需要现场或配件','observe':'观察与复验','deferred':'暂缓','done':'已完成'}
assert len(byid)==56
focus={
'23':'保持 AB30，实装 TU03-HWC01。看 PQ、HLG 合成后的格式和 SDR 切回，再做面板 HDR 验收。',
'10C':'电芯、保护反馈和 I²C 故障关断未证实，电荷泵保持关闭。充电专题暂停。',
'19':'HEVC Main 硬编仍只列软编。补同源服务、库与 XML，再验编码及回解。硬解已另测。',
'47':'07 离线 APK 报告在 shade47/apk-travel.json。需机主亲点真实镜像授权，再验投屏前、中、后下拉。',
'08D':'短时规则保关联，长睡仍会掉线。核配置、PCIe 唤醒、睡眠数据面和唤醒回连。',
'17':'Vulkan 和 GLES 已有上屏证据，10 位 EGL 配置仍缺，HDR 后验 Mesa 候选。',
'10A':'等已知 CDP 和非 PD 的 Type-C 各电流档电源。充电专题暂停。',
'10B':'充电专题暂停。重启时测带线重协商、固定 9 V 和 PPS 保护。',
'16':'同温对比高刷入口、切应用、视频、省电和外屏恢复。144 Hz 显示模式不能代表每个应用满帧。',
'02':'接真实扩展坞，正反两向联测视频与 Hub 根端口。',
'09':'对照纯电池关机与插电启动，核首个电池回调和画面资源。充电专题暂停。',
'11':'同帧关联输入、CPU、GPU、HWC 和 vblank，核最近任务中段掉帧。',
'12':'测新触摸打断回弹到滑动接管的耗时。',
'13':'比对冷暖启动首帧、窗口和桌面动画坐标。',
'14':'固定负载和温度后量化持续帧时间、功耗及带宽。',
'21':'同一许可素材分别测 4K 60 与 120 帧，核 PTS、丢帧和呈现。',
'22':'同素材对照系统解码与目标应用，区分网络、解码和呈现。',
'24':'依赖 #23。用合法授权内容验证动态元数据和受保护链路。',
'28':'用真实模拟与数字设备核 USB 类型和音频路由。',
'29':'实测配对、音频与输入、休眠后重连。',
'30':'用独立测试卡验证识别和供电。',
'31':'用真笔联测吸附充电、触控与输入事件。',
'HALL':'脱坞检查合盖开关的注册和事件路由。',
'36':'原基底双向 1440p 外屏已确认。故障清理、4K 和外屏音频待验。',
'04':'内外屏恢复和重入仍缺实机样本。等自然现场。',
'05':'如拔坞附近再重启，同次核 USB、PMIC 和 pstore。',
'06':'此前受电停滞未稳定复现，仍需独立电流和 PMIC 中断证据。',
'43':'自然重启后核早期记录与消费清理。',
'APEX':'复发时按时序比对 bootreason、apexd、init 与挂载。',
'08A':'同一次扫描核目标 AP、内核、native 和框架的时基。',
'08B':'等自然断流，记录第一次断连和恢复过程。',
'08C':'核固件版本与恢复路径，等自然 RDDM。',
'15':'故障发生时关联显示导入、资源释放和 fence。',
'18':'结合内存、唤醒源与主机电源状态查停滞。',
'20':'核正式固件客户端的失败退出与连续编解码恢复。',
'25':'首次对焦和后摄补光已验。保留前摄、无补光和重复扫焦观察。',
'37':'新内核复核模块、加载顺序、版本和符号。B01 已核 6903 个 CRC。',
'44':'按机主要求暂停追查，复现再处理。长期待机分组未验。',
'33':'机主接受电脑直连 USB 2.0，保留 USB 3.x 专题。',
'27':'待核人脸识别的真实硬件及原生框架能力。',
'41':'复核 4 KiB 例外与 16 KiB 页适配。',
'38':'补齐工具链、源码、设备树、固件和构建清单。',
'42':'按调用方、标签与最小权限逐项核验。',
'45':'核 update_engine、快照和分区布局后再验证。',
'46':'依赖 #38，复核干净仓库和最小构建输入。'}
assert set(focus)=={r['id'] for r in q if r['state']!='done'}
lines=['# TB371FC · 待办与实测状态','',
       '2026-12-21 北京时间，V01 和 B01 已完成。共 56 张任务卡，11 张完成，45 张仍开放。开放项包括观察、待配合和暂缓事项，不能按 45 个已确认故障理解。最新状态用项目根的 `.\\NEXT.cmd list` 查看。','',
       '**优先 #23。** 系统默认 Turnip 的 P010 采样已修复，10 位 sRGB 图层已实测扫出 AB30。PQ 和 HLG 视频仍为 AB24 SDR。HWC01、8 位抖动、DSPP Gamma 尚未实装。虚拟显示的 SF 修复已跑测试程序，系统服务仍为原版。','',
       '另记汽水音乐。上轮固定横屏冷启 5/5 自动进首页。自动旋转时 3/5 停在首页，2/5 进入横屏播放页，空白 0 次。应用启动策略保留。该项未单设任务卡。','']
for state,title in states.items():
    subset=[r for r in q if ('ready' if r['id']=='23' else r['state'])==state]
    lines+=['## '+title+' · '+str(len(subset)), '']
    if state=='done':
        lines+=['、'.join(f"#{r['id']} {r['title']}"for r in subset)+'。','']
    else:
        lines+=['| 编号 | 项目 | 下一步或解阻条件 |','|---|---|---|']
        for r in subset:lines.append(f"| {r['id']} | {r['title']} | {focus[r['id']]} |")
        lines.append('')
todo='\n'.join(lines)+'\n'
def read(f):return f.read_text(encoding='utf8').strip()
body=read(R/'ANTIGRAVITY.md')+'\n\n---\n\n'+read(R/'ANTIGRAVITY-INDEX.md').replace('# #23 实机断点','# 内屏 HDR 实机断点')+'\n\n---\n\n'+read(PROOF/'plan.md').replace('# #23 · V02 单独实装 HWC01','# V02 单独实装 HWC01')+'\n'
summary=js(PROOF/'HANDOFF-B01.json')
for name,expected in summary['hashes'].items():assert hashfile(E/name)==expected
for name,expected in summary['pcTools'].items():assert hashfile(W/name)==expected
assert body.count('```')%2==0 and 'TB371FC_OWNER' in body and 'TU03-HWC01' in body
def put(path,b):
    if not path.exists():
        with path.open('xb')as f:f.write(b)
    assert path.read_bytes()==b
    print(path.name,len(b),hashfile(path)[:16])
if sys.argv[1]=='prepare':
    put(PROOF/'OPEN-ITEMS.md',todo.encode())
    put(W/'TB371FC-Antigravity.md',body.encode())
else:
    assert (PROOF/'OPEN-ITEMS.md').read_bytes()==todo.encode()
    assert (W/'TB371FC-Antigravity.md').read_bytes()==body.encode()
    out=W.parent/'outputs'
    put(out/'TB371FC-Antigravity.md',body.encode())
    put(out/'TB371FC-issues.md',todo.encode())
    with zipfile.ZipFile(out/'TB371FC-B01-evidence.zip','x',zipfile.ZIP_DEFLATED)as z:
        for file in [out/'TB371FC-Antigravity.md',out/'TB371FC-issues.md',PROOF/'HANDOFF-B01.json',PROOF/'b01-kms.json',PROOF/'v01.receipt.json',PROOF/'b01.receipt.json',PROOF/'vendor-gates.log',ROOT/'target.patch',ROOT/'hwc-original.patch',ROOT/'ab30/0001-dpu-linear-ab30.patch',ROOT/'patches/mesa/0003-turnip-p010.patch',ROOT/'hwc-selection.log']:
            z.write(file,file.name)
    with zipfile.ZipFile(out/'TB371FC-B01-evidence.zip')as z:
        assert z.testzip() is None
        for name,h in summary['hashes'].items():
            if Path(name).name in z.namelist():assert sha(z.read(Path(name).name))==h
        print('ZIP PASS',len(z.namelist()),hashfile(out/'TB371FC-B01-evidence.zip'))
    print('Queue',Counter(r['state']for r in q),'owner',repr(live['owner']))
