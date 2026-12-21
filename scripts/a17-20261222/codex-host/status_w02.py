"""Offline project snapshot. No device commands, no changes to project state."""
from pathlib import Path
import json, re, hashlib, collections, html
E=Path('<PROJECT_ROOT>')
R=E/'live-1221-01a2965a-w08'
G=Path('<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch')
O=Path(__file__).resolve().parent.parent/'outputs'
def read(f):return f.read_text(encoding='utf-8-sig')
def js(f):return json.loads(read(f))
def sha(f):
    with f.open('rb')as x:return hashlib.file_digest(x,'sha256').hexdigest()
queue=js(E/'queue.json')
q={r['id']:r for r in queue}
assert len(queue)==len(q)==56
cnt=collections.Counter(r['state']for r in queue)
assert cnt=={'blocked':2,'human':19,'observe':16,'deferred':7,'done':12}
assert not any(r['owner']for r in queue)
assert [r['id'] for r in queue if r not in js(E/'queue.previous.json')]==['08D']
live=js(R/'ag-b02.receipt.json')
assert live['readback'] and (live['boot'],live['vendor'],live['system'])==('W02','V12','S03')
checks=[('boot',R/'w02'),('vendor',R/'v12e'),('system',E/'live-1221-01a2965a-r6/system-media32-hdr10p2-sf10')]
flog=read(R/'ag_w02.log')
for k,folder in checks:
    img,=folder.glob('*.img')
    assert sha(img)==live[k+'_sha']
    assert str(img.stat().st_size)+' '+live[k+'_sha'] in flog
assert 'VERIFIED W02 ON V12+S03!'in flog
assert 'WMI_STA_KEEPALIVE_INTERVAL_DEFAULT' in read(R/'w02/wow.new.c')
assert 'WMI_STA_KEEPALIVE_METHOD_NULL_FRAME' in read(R/'w02/wow.new.c')
assert sha(R/'w02/candidate.ko')==live['ath11k']['sha256']
assert sum(m['checks']for m in js(R/'w02/modules.json').values())==6904
t=js(G/'w02_v12_verify.json')['tests']
assert [r['kind']for r in t]==['none','adb','syn']
assert all(r['same_port'] and r['same_adbd']and r['tls_after']['ok'] and all(r[k]==0 for k in ['fw_delta','deauth_delta','assoc_delta','ath_err_delta'])for r in t)
durs=[max(float(s.split('dur=[')[1].split(']')[0].split()[1])for s in r['log'] if 'PCIe PME' in s)for r in t]
assert [round(v,3)for v in durs]==[13.319,3.074,7.057]
assert [r['event']['elapsed']for r in t[1:]]==[.594,.141]
old=read(O/'TB371FC-V11-open.md')
notes={i:n for i,title,n in re.findall(r'^\| ([\w]+) \| ([^|]+) \| ([^|]+) \|$',old,re.M) if i in q}
assert set(notes)=={k for k in q if q[k]['state']!='done'}
notes.update({
'08D':'W02 + V12 已通过短时硬件唤醒。原 ADB 通道长睡后是否仍可用、空闲重连和待机耗电仍未证实。详见前面的专项记录。',
'10C':'固定 PD 旧测约 22.91 W。PPS 电荷泵仍关闭，电芯、独立反馈、短时保护和 I²C 异常关断未验。充电专题按机主要求暂停。',
'47':'机主曾在镜像投屏退出后遇到无法下拉。07 候选已编译。需机主亲点授权，按投屏前、弹窗、投屏中、退出后同次取证。',
'08A':'旧版已修扫描时间戳，目标网络曾通过 10 轮主动扫描。若复发需同次比对内核、原生服务和框架。',
'08B':'旧版负载下出现过断流。仍需自然复现时区分链路、地址、DNS 和固件异常。无线调试断开本身不足以定因。',
'08C':'W02 对照保留 WR01 无线恢复修复。仍缺真实固件异常后的自动恢复验证。',
'16':'此前默认渲染率从 48 恢复到 144 Hz，60/120/144 Hz 切换有记录。还需验证设置入口、应用帧率、视频、省电、温升和外屏恢复。',
'17':'EGL 10 位配置和离屏精度已验。早期 Android 17 Vulkan Profile 检测有 16 个条件未满足，现版需重跑。',
'23':'已装 10 位合成、8 位抖动和 Gamma 表接口，S03 已合入虚拟屏修复。实屏色域、峰值、左右一致性、灰阶高光、非零 Gamma 分通道与复位仍需实测。',
'24':'HDR10+ 动态映射有虚拟显示证据，真实全屏影片和受保护播放待验。JamesDSP 已在静音流验证，实际听感待验，控制端未预装。',
'37':'W02 已核 106 个启动模块、15 个 vendor 模块和 6,904 项符号 CRC。后续换核须复核配套、依赖和顺序。',
'38':'已有分组件增量环境。干净全量重建仍需补工具、源码和清单。S04 的 HWUI 帧计时补丁因缺少主机 bindgen 未装。',
'42':'最后专项记录为 Permissive。正式 Enforcing 策略的最小权限和回归仍待完成，本轮未查询设备。',
'20':'V11 已通过 5 轮编解码切换。真实固件异常后的恢复和 streamoff 失败时的清理路径仍未验。',
'43':'异常重启后需确认故障证据留存与消费清理。W01 曾黑屏，现版启动已通过，旧事件的触发原因未证实。'})
blocks=[('blocked','仍有阻塞'),('human','待现场或设备验收'),('observe','观察与回归'),('deferred','暂缓')]
first='08D 47 10C 11 12 13 14 16 23 24 21 22 08A 08B 08C 17 20 36 04 05 06 38 42 45 46'.split()
order=sorted(notes,key=lambda i:first.index(i) if i in first else len(first))
title='TB371FC · W02 剩余问题清单'
intro='2026-12-21 18:23（北京时间）队列快照。W02 + V12 + S03 已启动，三分区读回与本机镜像 SHA-256 相符，17 项服务和双路 ADB 通过。56 张任务卡中 12 项已结案，44 项开放。仅 #08D 从阻塞转为待验。本次只核对记录，未操作平板。'
points=[
'3 组受控休眠保持关联，固件没有重启，adbd 和监听端口保持不变。旧无线通道在测试开始约 4 秒时响应，用时 594 ms。约 8 秒时的新 TCP 连接用时 141 ms。后者只测了 TCP 建连。',
'静置组名为 quiet_25s，最长一次连续睡眠约 13.32 秒。脚本保留 USB 供电、临时断开 USB 数据，日志也有 USB 忙导致的挂起失败。尚缺拔线、无轮询的 3 轮 10–60 分钟测试。应先请求原无线通道，再单独测重连、地址、DNS、完整 HTTPS 请求及耗电。',
'W02 的 ath11k 在挂起时恢复了固件 NULL 帧保活调用。现有结果未证明固件实际发包，也无法据此宣称完全无保活。电脑端另有 ADB 探测与手机助手查询，可能干扰休眠和原连接判定。',
'四条硬件过滤规则匹配常见 IPv4/IPv6 TCP SYN 和 PSH+ACK。未验证带扩展头、其他标志组合或所有应用通知的唤醒能力。']
sources='核对依据包括 queue.json、BASELINE.md、ag-b02.receipt.json、ag_w02.log、w02/wow.new.c 和反重力会话的 w02_v12_verify.json。旧 ANTIGRAVITY.md 与 GEMINI-HANDOFF.md 仍写着 W01 启动待核，早于本次收据。'
lines=['# '+title,'',intro,'','## #08D 无线调试 · 短测通过，长睡未验','']+['- '+s for s in points]+['']
parts=[]
esc=html.escape
for state,name in blocks:
    ids=[k for k in order if q[k]['state']==state]
    assert len(ids)==cnt[state]
    lines+=['## '+name+' · '+str(len(ids)),'','| 编号 | 任务 | 已有进展和剩余条件 |','|---|---|---|']
    rows=[]
    for k in ids:
        label=q[k]['title']
        lines.append(f'| {k} | {label} | {notes[k]} |')
        rows.append(f'<tr><th scope="row"><span>#{k}</span>{esc(label)}</th><td>{esc(notes[k])}</td></tr>')
    parts.append(f'<section data-state="{state}"><h2>{name} <small>{len(ids)}</small></h2><table><tbody>{"".join(rows)}</tbody></table></section>')
    lines.append('')
lines+=['## 记录范围','',sources,'']
css="""*{box-sizing:border-box}body{margin:auto;max-width:1020px;padding:32px 22px 60px;color:#173042;background:#f6f8fa;font:16px/1.7 system-ui,'Microsoft YaHei',sans-serif}h1{font-size:clamp(25px,4vw,34px);line-height:1.3}h2{font-size:20px;line-height:1.45;margin:22px 0 10px}small,footer{color:#516b78}small{font-size:15px}article{border-left:4px solid #007d70;background:#e5f3ef;padding:12px 20px;margin:20px 0}article h2{margin-top:4px}article p{margin:9px 0;font-size:15px}nav{display:flex;flex-wrap:wrap;gap:7px;padding:10px 0;background:#f6f8fa;position:sticky;top:0}button,input{background:white;color:#173042;border:1px solid #bcced4;padding:8px 11px;border-radius:7px;font:inherit;font-size:14px}button{cursor:pointer}button[aria-pressed=true]{background:#155e61;color:white;border-color:#155e61}input{flex:1;min-width:150px}table{width:100%;background:white;border-collapse:collapse}th,td{text-align:left;border-bottom:1px solid #dce4e8;padding:12px;vertical-align:top}th{width:32%;font-size:15px}th span{display:block;font-size:13px;color:#07716a;font-weight:700}td{font-size:15px}footer{margin:24px 0;font-size:13px}#count{font-size:14px;color:#486475}[hidden]{display:none!important}@media(max-width:600px){body{padding:14px}th,td{display:block;width:100%;padding:8px 12px}th{border:0;padding-bottom:0}th span{display:inline;margin-right:10px}nav{position:static}}@media print{nav,#count{display:none}tr{break-inside:avoid}body{padding:0;background:white}}"""
buttons=''.join(f'<button data-filter="{s}" aria-pressed="{str(s=="all").lower()}">{title1} {n}</button>'for s,title1,n in [('all','全部',44)]+[(s,label,cnt[s])for s,label in blocks])
script="""const query=document.querySelector('input'),buttons=[...document.querySelectorAll('button')];let state='all';
function update(){let n=0;for(const b of buttons)b.setAttribute('aria-pressed',String(state===b.dataset.filter));for(const s of document.querySelectorAll('section')){let m=0;for(const r of s.querySelectorAll('tr')){r.hidden=!(state==='all'||s.dataset.state===state)||!r.textContent.toLowerCase().includes(query.value.trim().toLowerCase());if(!r.hidden)m++}s.hidden=m===0;s.querySelector('small').textContent=m;n+=m}document.getElementById('count').textContent='当前显示 '+n+' / 44 项'}
for(const b of buttons)b.onclick=()=>{state=b.dataset.filter;update()};query.oninput=update;update();"""
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}</style></head><body><h1>{title}</h1><p>{esc(intro)}</p><article><h2>#08D 无线调试 · 短测通过，长睡未验</h2>{''.join('<p>'+esc(s)+'</p>'for s in points)}</article><nav>{buttons}<input type="search" aria-label="搜索任务" placeholder="编号或关键词"></nav><div id="count" aria-live="polite">全部 44 项</div>{''.join(parts)}<footer>{esc(sources)}</footer><script>{script}</script></body></html>"""
from lxml import html as parser
assert len(parser.fromstring(page).xpath('//tr'))==len(notes)==44
for ext,raw in [('md','\n'.join(lines)),('html',page)]:
    assert not re.search(r'(?:\d{1,3}\.){3}\d{1,3}|(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}',raw)
    path=O/('TB371FC-W02-open.'+ext)
    path.write_text(raw,encoding='utf8')
    print(path.name,path.stat().st_size,sha(path)[:12])
print('OK',cnt,'readback',live['finished'],'elapsed',durs)
