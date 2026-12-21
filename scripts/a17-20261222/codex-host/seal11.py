from baseline11 import *
from collections import Counter
import hashlib
assert own()=='19'
site=js(OUT/'site.json')
def savecopy(f,b):
    f.parent.mkdir(exist_ok=True,parents=True)
    if not f.exists():
        with f.open('xb')as x:x.write(b)
    assert f.read_bytes()==b
def put(f,text):
    savecopy(f,(text.rstrip()+'\n').encode('utf8'))
def dump(f,o):put(f,json.dumps(o,indent=2,ensure_ascii=False))
def single(s):
    f,=OUT.glob(s)
    r=js(f)
    assert r['clean'] and not r['after']['screenOn'] and r['after']['playing']==0 and 'volume is 1 'in r['after']['volume']
    assert all(a==r['after'][k]for k,a in r['before'].items()if k!='time')
    return r
a=single('ag-roundtrip-*.json')
c=single('old-control-*.json')
m=single('app-client-verify1-*.json')
assert a['exit']==c['exit']==0 and m['pass'] and 'VERIFIED_APP'in m['lines']
assert 'HEVC_ENC_PROBE_RC=0' in a['lines']
assert sum(l.startswith('  DEC_ROUNDTRIP') and 'eos=true'in l for l in a['lines'])==3
assert sum('selected=c2.v4l2.hevc.encoder'in l for l in c['lines'])==2 and 'c2.v4l2.avc.encoder frames=4 monotonicPTS=true CSD0+1=true EOS=true'in c['lines']
assert sum(l.startswith('LIMIT ')and 'selected=null'in l for l in m['lines'])==3
cases=[]
for i,l in enumerate(m['lines']):
    if not l.startswith('SELECT')or not l.endswith('.encoder'):continue
    _,dim,encoder=l.split()
    enc,dec,result=m['lines'][i+1:i+4]
    assert dec==l.replace('.encoder','.decoder')
    codec=encoder.split('.')[2]
    frames=int(enc.split()[1].split('=')[1])
    csd='[32, 33, 34]' if codec=='hevc'else'[7, 8]'
    assert enc==f'ENC frames={frames} ptsOK=true eos=true csd={csd} keys=1'
    ok=re.fullmatch(r'DEC frames=(\d+) ptsOK=true eos=true sampleCount=(\d+) maxErr=(\d+)',result)
    assert int(ok[1])==frames and int(ok[2])==frames*384 and int(ok[3])<=5
    cases.append(dict(codec=codec,size=dim,frames=frames,pts=True,eos=True,csd=csd,samples=int(ok[2]),maxError=int(ok[3])))
assert len(cases)==5 and sum(x['frames']for x in cases if x['codec']=='hevc')==16
assert sum(x['frames']for x in cases if x['codec']=='avc')==10
assert sum(x['samples']for x in cases)==9984 and max(x['maxError']for x in cases)==1
assert site['services']==17 and site['readback']
def step(n):
    return (SCR.parent/'.system_generated/steps'/str(n)/'output.txt').read_bytes().decode('utf8','replace').replace('\0','')
egl=next(l.strip()for l in step(1834).splitlines()if 'EGL10_RENDER vis=43 glErr=0x0'in l)
assert 'RGBA10=(500,701,202,3)'in egl
assert 'V11_RESTORED=1 RC=0' in step(1868)
checks=[l for l in step(1879).splitlines()if l.startswith(('NEEDED_IDENTICAL:','V11_TREE_OK','V11_PACKED '))]
assert len(checks)==6
hdr=js(ROOT/'sys-s03-s04/hdr10p_sf_s03_sf10.json')
assert hdr['tombstones_unchanged']and hdr['1010102']['dynamic']['done']['frames']==12 and hdr['1010102']['dynamic']['done']['fmt']==43
artifacts={'AntigravityProbe/HevcEncProbe.java':SCR/'HevcEncProbe.java','AntigravityProbe/Check19.java':E/'live-01a293b9-r4/Check19.java','Verify11/Verify11.java':W/'client-verify1/Verify11.java','Verify11/AndroidManifest.xml':W/'client-verify1/AndroidManifest.xml','Verify11/verify.apk':W/'client-verify1/verify.apk','Verify11/egl10_render_test.c':SCR/'probes/egl10_render_test.c'}
for path,src in artifacts.items():savecopy(OUT/path,src.read_bytes())
assert hashfile(OUT/'Verify11/Verify11.java')==m['source'] and hashfile(OUT/'Verify11/verify.apk')==m['sha']
assert all((W/'client-ag'/p.name).read_bytes()==p.read_bytes()for p in [SCR/'HevcEncProbe.java',E/'live-01a293b9-r4/Check19.java'])
record=dict(date=m['end'],readback=True,query='regular codecs, hardware encoder and decoder',appUid=True,tests=cases,limitsRejected=['8192x4320','90fps','50Mbps'],egl=egl,pack=checks,sdiff={tag:hdr[tag]['diffs']['A_vs_B'] for tag in ('1010102','8888')},sources={p:hashfile(v)for p,v in artifacts.items()},externalReview=dict(job_id='41ce27334d98c1b23944773b8be724c5',scope='generic YUV sampling review only',state='succeeded',sharedFiles=[]))
dump(OUT/'checks.json',record)
images=site['images']
images['k1']=imageof('k1')
assert receipt('k2')['rollback']==images['k1']['sha256']
def line(tag):
    v=images[tag]
    return f"{tag.upper()} {v['label']}，{v['size']} B，`{v['sha256']}`，`{v['file']}`"
def hostchange(p,want,data):
    prev=OUT/'prior'/p.name
    if p.read_bytes()==data:return
    orig=p.read_bytes();assert hashlib.sha256(orig).hexdigest()==want,p.name
    savecopy(prev,orig)
    tmp=OUT/('update-'+p.name)
    tmp.write_bytes(data);assert p.read_bytes()==orig
    tmp.replace(p)
    assert p.read_bytes()==data
def original(p):
    prev=OUT/'prior'/p.name
    return (prev if prev.is_file()else p).read_text(encoding='utf-8-sig')
rel=OUT.relative_to(E).as_posix()
rows='\n'.join('| {codec} | {size} | {frames} | {samples} | {maxError} |'.format(**r)for r in cases)
report=f"""# TB371FC · V11 实装收尾

2026-12-21 北京时间。反重力会话 37487d7c-c346-4d02-af34-43bcbcd80cd7 已刷至 K2 + S03 + V11，最后一项探针构建因 shell 引号嵌套中断。本次用 Windows SDK 完成该探针并实测，无新增分区写入。三分区按实装长度回读，17 个服务、A 槽 successful、USB 与已配对 TLS 均通过。

## 普通应用编解码验收

系统常规 MediaCodecList 选择 c2.v4l2 编解码器。应用无权限、无网络，不开摄像头、不播放声音。使用 30 fps 时间戳的灰阶条，1080p 8 Mbps、2160p 20 Mbps。表中为无权限应用一次顺序切换的结果。

| 编码 | 分辨率 | 编码并回解的帧数 | Y/U/V 样本数 | 最大绝对差 |
|---|---|---:|---:|---:|
{rows}

每帧按裁切区和各平面行距、像素间距取样。共 9984 个样本，阈值 5，最大实际偏差 1。五组时间戳逐帧匹配，均有关键帧，编解码都收到 EOS。HEVC 有 VPS、SPS、PPS，AVC 有 SPS、PPS。8192×4320、1080p 90 fps、1080p 50 Mbps 三组分别查询，均未选到 HEVC 编码器。这里验的是格式发现边界。测试长度不足以评价长时间录像或高帧率连续性能。

独立复跑原 HevcEncProbe，1080p 两轮各 6 帧、4K 一轮 4 帧，返回 0。原 Check19 客户端的两档 HEVC Main 从 null 变为硬件编码器，AVC 原 4 帧回归通过。未增加崩溃记录、Venus 故障计数未增长，Codec2、HWC、SF 进程不变。临时应用与探针已移除，息屏，媒体音量 1，无播放。

## 同批变更

- V09 黑屏后已退回 V08，再装 V09B。默认与峰值资源均为 144。原会话记录正常渲染 48 → 144 Hz，峰值 60、120、恢复默认 144，省电时 48。V11 再核渲染率 144 Hz。应用持续帧率、特定动画和功耗仍需分别评估。
- S03 包含 SurfaceFlinger 虚拟显示 10 位目标修复。反重力留存的两种格式均能区分动态映射的 A/B 场景。物理面板亮度、色域与受保护视频另验。S04 的 HWUI 帧计时补丁因缺 host bindgen 未编成，未装。
- V10 的 EGL RGB10A2 配置从 0 增至 12，保留 8 位选择。原会话 FD650 离屏回读 (500,701,202,3)，无 GL 错误。V11 已核对 EGL 库未变。此结论不覆盖完整 Vulkan Profile。
- V11 对 V10 改动 3 个 Codec2 库和 media_codecs_c2.xml，698 项对比无未标记项。本次还补核了收据 extra 中未逐一列出的 common 和 components 库。正常销毁及重入通过，设备异常后的恢复未测试。

## 实装及回退索引

{chr(10).join('- '+line(k) for k in ['k2','v11','s03'])}

V11 的直接 vendor 回退件是 V10，S03 的直接 system 回退件是 S02。更早的 V10、V09B、K2 分别对应 V09B、V08、K1。V09 为失败试验，保留原始记录。各条为历史单步关系，未验证任意跨版本组合。

{chr(10).join('- '+line(k) for k in ['v10','v09b','v08','s02','k1'])}

项目证据存于 `{rel}`。`site.json` 为本次现场核对，`checks.json` 为汇总，`app-client-*.json` 为普通应用结果，`ag-roundtrip-*.json` 和 `old-control-*.json` 为原测试结果。"""
put(OUT/'RESULT.md',report)
base=E/'BASELINE.md'
history=original(base).split('\n',1)[1].lstrip().replace('## 当前 ·','## 此前 ·',1)
header=f"""# TB371FC 最近实装 · K2 / S03 / V11

## 当前 · {images['v11']['finished']} · V11，16:31 复核

- boot_a {line('k2')}
- vendor_a {line('v11')}
- system_a {line('s03')}
- 上一步仅变更 vendor_a。V11 直接回退件为 {line('v10')}。各步回退关系见 `{rel}/RESULT.md`。
- V09 首版黑屏后回退 V08。成功链为 V09B 默认 144 Hz → S03 虚拟屏 10 位 → V10 EGL 10 位 → V11 HEVC Main 硬编及释放重入。S04 因缺 host bindgen 未实装。
- 反重力已完成上述刷写。本次收尾未写分区。复核 A 槽 successful、双路 ADB、17 项服务、三分区精确回读、4 个 V11 变更文件。无权限客户端 HEVC 16/16、AVC 10/10，含 1080p 和 4K。证据见 `{rel}/` 及上级目录 v09b、s03、v10、v11 各步收据。
- 下方各条均为此前镜像及验收记录。新任务按最新基底和授权执行。

"""
hostchange(base,'7fce00b01f50603b6f2176eff34eff91a4420cd579794d3972246f68e1bea9f2',(header+history).encode())
ag=E/'live-1221-fc-r5/ANTIGRAVITY.md'
s=original(ag).split('**从 V02 接手。**')[0].replace('按当前队列领取 #23。','按机主最近指定的任务和现场队列接手。')
s=s.replace('机主已全权交办本轮 #23 的 boot_a、vendor_a 实装、复测和对应回退。由现场接手人执行，无需逐步询问。','在机主授权范围内由现场接手人执行，无需逐步询问。').replace('遇阻继续推进 HDR 链路上的独立工作。','遇阻继续推进同一任务内的独立工作。')
s+=f'**本次已收尾。** 实装 K2 + S03 + V11，已验 144 Hz、EGL 10 位和 HEVC Main。见 `{rel}/RESULT.md`。旧 V02 步骤已完成，后续以现场回读和最新任务为准。\n'
hostchange(ag,'1a62361337d91ec262bbab05256ad3549f56852ec6648d8c861be952021b83a8',s.encode())
idx=ag.with_name('ANTIGRAVITY-INDEX.md')
s=fr"""# TB371FC · 2026-12-21 V11 收尾

项目根 `E:\TB371FC-Repair-1219`。以 `BASELINE.md` 第一节和现场回读为准。运行 `.\NEXT.cmd show` 查看当前占用，`.\NEXT.cmd list` 查看待办。

- 当前组合 K2 + S03 + V11。见 [实装、验收与逐步回退索引](../{rel}/RESULT.md) 和 [现场核验](../{rel}/site.json)。
- V09 首版黑屏，已由 V08 恢复并改用 V09B。V10 提供 EGL 10 位。V11 正式服务已完成 HEVC 与 AVC 的 1080p、2160p 回解测试。S04 缺 host bindgen，未实装。
- 原 B01 → V02 交接已归档，`{rel}/prior/ANTIGRAVITY-INDEX.md` 中的操作号和回退组合属于历史。构建用 TB371FC-Rescue-1219，AOSP 同图单任务 -j4，ACK -j12，保留 out。
- 旧卡 #23 提到的虚拟显示 sf.patch 已随 S03 落地。内屏、投屏、受保护视频与其他专项需按各自场景验收。
"""
hostchange(idx,'ba26f618391e49715aef40e2f6447c5b6c942a4954b80d1deb68508de64692f9',s.encode())
print('sealed',len(cases),'cases',hashfile(base),hashfile(OUT/'RESULT.md'))
