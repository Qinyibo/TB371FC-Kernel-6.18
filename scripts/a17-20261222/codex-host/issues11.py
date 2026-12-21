from pathlib import Path
import ast,collections,json,zipfile,hashlib,re
W=Path(__file__).resolve().parent
E=Path('<PROJECT_ROOT>')
I=E/'live-1221-01a2965a-r6/install-01'
C=I/'close-v11'
O=W.parent/'outputs'
rows=json.loads((E/'queue.json').read_text(encoding='utf-8-sig'))
states=collections.Counter(r['state'] for r in rows)
assert states=={'blocked':3,'observe':16,'human':18,'deferred':7,'done':12}and all(not r['owner']for r in rows)
notes=ast.literal_eval(next(s.value for s in ast.parse((W/'ag-files.py').read_text(encoding='utf8')).body if isinstance(s,ast.Assign)and isinstance(s.targets[0],ast.Name)and s.targets[0].id=='focus'))
del notes['19']
notes.update({
'08D':'旧版长睡后离网，亮屏可恢复。短时保持连接已验证，长睡数据通路及睡眠中接 USB 恢复未通过完整回归。',
'47':'机主报告镜像退出后无法下拉。07 候选已编译，需真实投屏授权前、弹窗、镜像中和退出后同次对照。普通桌面下拉不覆盖这个场景。',
'10C':'固定 PD 曾实测约 22.91 W。PPS 电荷泵保持关闭，电芯参数、短时保护、I²C 长期异常下的关断能力尚未验证。充电专题已暂停。',
'16':'默认渲染率 48 → 144 Hz 已实测，60、120、恢复默认 144 及省电 48 有记录。仍需设置界面、逐应用持续帧率、温升、续航和外屏恢复。',
'23':'AB30、8 位抖动、Gamma 表接口和 10 位虚拟屏已落地。仍缺物理面板峰值、色域、左右一致性、灰阶高光和非零 Gamma 各通道写入与复位测试。',
'24':'HDR10+ 逐场景差异已在虚拟显示实测。真实全屏、受保护视频和音频听感待验。JamesDSP 在静音流中已工作，管理端未预装。',
'17':'EGL RGB10A2 已从 0 增至 12 个，10 位离屏回读准确。旧测 Android 17 Vulkan Profile 尚有 16 项条件未满足，当前镜像需复测，不能把旧数量直接套过来。',
'20':'V11 已验证五轮编解码切换与正常释放重入。真实固件故障恢复未验。编码器清理分支中 streamoff 结果仍未检查，尚无该故障的现场复现。',
'02':'此前正反插均能外显并识别 10 Gbps Hub，仍缺外显同时多外设负载与恢复的持续验证。',
'11':'旧版报告最近任务切换中段掉帧。默认刷新率已修，需用当前版本重新对齐 CPU、GPU 和实际显示帧，判断是否仍掉帧。',
'12':'旧版报告回弹时触摸难以立即接管。当前版本需要测新按下至接管的时间。',
'13':'冷暖启动时的顿挫和位置跳变待复测。需要核桌面动画、窗口起止坐标和应用首帧。',
'21':'V11 的 4K 编解码短测使用 30 fps 时间戳。仍需分别验证 4K60、4K120 实播、丢帧和实际呈现。',
'22':'播放器和跑分视频卡顿待同素材 A/B，区分网络、应用搬运、解码和呈现。尚未证实是垃圾回收。',
'25':'已验后摄 800 万像素、首次对焦、保存、清晰度和补光。前摄完整拍摄、无补光和重复扫焦延迟保留观察。',
'37':'本次 K2 清单覆盖 106 个 boot 模块、15 个 vendor 模块、6903 个 CRC，内核 Build ID 和配置匹配。后续改内核时继续核依赖和加载顺序。',
'42':'最后专项记录为 Permissive，仍待按实际权限逐项收口并切换 Enforcing。本轮未重新查询当前模式。',
'44':'历史关机现象原因未定。长期待机耗电和稳定性欠验证，按机主要求暂停追查。',
'09':'历史关机后曾有光标闪烁。纯电池关机和接电充电动画待分开复测。专题暂停。'})
assert set(notes)=={r['id'] for r in rows if r['state']!='done'}
body=['# TB371FC · V11 剩余问题','',
'2026-12-21 北京时间。实装 K2 + S03 + V11。队列 56 项，完成 12 项，开放 44 项。开放项包含验收场景和长期观察，已经确认的故障少于这个数。','',
'**已修正**　系统默认渲染率恢复 144 Hz，EGL 10 位配置和像素回读通过，正式 HEVC Main 硬编可用。普通应用 HEVC 16/16、AVC 10/10 帧完成编码回解。','',
'**构建遗留**　S04 的 HWUI 帧计时补丁缺少主机工具 bindgen，编译停止，当前系统仍使用原 HWUI。此次核对的是计时修正，实际交互掉帧仍需另测。V09 首版黑屏后已回退，现行高刷修改来自 V09B。','',
'**复测范围**　高刷、图形、视频和音频的历史证据已与新实装记录区分。本次补测编解码并核对版本，没有重测 Wi-Fi、外设、长待机及人工场景。','']
for key,title in [('blocked','仍有阻塞'),('human','待现场、配件或仪器验收'),('observe','观察与回归'),('deferred','暂缓'),('done','已完成的任务卡')]:
    group=[r for r in rows if r['state']==key]
    body.extend([f'## {title} · {len(group)}',''])
    if key=='done':
        body+=['、'.join('#'+r['id']+' '+r['title']for r in group)+'。','']
        continue
    body+=['| 任务 | 项目 | 现状与剩余条件 |','|---|---|---|']
    body += [f"| {r['id']} | {r['title']} | {notes[r['id']]} |"for r in group]
    body+=['']
body+=['另记汽水音乐。此前固定横屏冷启动 5/5 进首页。自动旋转时 3/5 到首页、2/5 到横屏播放页，未出现空白。当前版本尚未重新抽测。','']
def put(f,content):
    if not f.exists():
        with f.open('xb')as stream:stream.write(content)
    assert f.read_bytes()==content
stat=O/'TB371FC-V11-open.md'
put(stat,'\n'.join(body).encode())
result=O/'TB371FC-V11-result.md'
put(result,(C/'RESULT.md').read_bytes())
files={'status.md':stat,'RESULT.md':result,'site.json':C/'site.json','checks.json':C/'checks.json'}
for file in [*C.glob('*-*.json'),*C.glob('AntigravityProbe/*.java'),*C.glob('Verify11/*.java'),C/'Verify11/AndroidManifest.xml',C/'Verify11/egl10_render_test.c']:
    files[file.relative_to(C).as_posix()]=file
for slot in ['v09b','s03','v10','v11','k2']:
    files['receipts/'+slot+'.json']=I/(slot+'.receipt.json')
checks={k:hashlib.sha256(p.read_bytes()).hexdigest()for k,p in files.items()}
zpath=O/'TB371FC-V11-checks.zip'
if not zpath.exists():
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED)as z:
        for k,p in files.items():z.write(p,k)
        z.writestr('SHA256SUMS',''.join(h+'  '+k+'\n'for k,h in checks.items()))
with zipfile.ZipFile(zpath)as z:
    assert z.testzip()is None
    for f,v in checks.items():assert hashlib.sha256(z.read(f)).hexdigest()==v
    print('verified',len(checks),'files',zpath.name,'open',len(notes))
assert len([line for line in body if re.match(r'\| (?:\d+\w*|APEX|HALL) \|',line)])==44
print(states)
