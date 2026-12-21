from site7 import *
owner()
lines=['# #23 · V02 单独实装 HWC01','',
       '机主已交办 #23 实装。V01、B01 已完成。当前基底为 AB30、TU03、MEDIA32。保持 A 槽和用户数据，单次实装一个目标分区。接手时以 BASELINE.md 和现场精确回读为准。','',
       '| 角色 | 文件 | 字节 | SHA-256 |','|---|---|---:|---|']
for name,(f,n,h) in [('当前 boot_a',B['AB30']),('当前 vendor_a / V02 回退',V['TU03']),('V02 新 vendor_a',V['TU03-HWC01']),('system_a 核对',MEDIA),('B01 回退',B['ROLE03B']),('V01 回退',V['PHOTO25'])]:
    lines.append(f'| {name} | {f.name} | {n} | `{h}` |')
lines+=['','## V02 正向','',f'在原台式机 `{W}` 中执行，当前窗口的 `TB371FC_OWNER` 应与 NEXT #23 实际领取者一致。核验 `site7.py AB30 TU03` 和 `BASELINE.md` 的条件后执行第一步。当前 HWC `{HW0}`，目标 `{HW1}`。两份 vendor 只差这个服务，696 项的其他内容及标签一致，见 `vendor-gates.log`。','',
    '第一步进入有线恢复模式，生成本次变更记录。','',
    '```powershell','python.exe -B -u .\\install7.py enter v02 vendor AB30 TU03 TU03-HWC01','```','',
    '核对 READY TWRP。V01 曾在请求 recovery 后停在 bootloader。若复现，先保留 90 秒现场，用 see7.py 确认，按 install7.py 中的 fbgate() 核同机、A 槽与供电。若证实在正确的 bootloader，向已核实的串号执行一次 fastboot reboot recovery，再用 tw_find() 和 tw_state(t,"AB30","TU03") 核实 TWRP。','',
    '第二步在同机 TWRP 确认 vendor_a 已卸载、容量与基底一致，再执行单次写入。','',
    '```powershell','python.exe -B -u .\\install7.py write-once v02 vendor AB30 TU03 TU03-HWC01','```','',
    '等到 VERIFIED 后复测。若连接中断或状态异常，保留 90 秒并核实分区内容与 .attempt、收据，凭实际状态决定恢复动作。','',
    '## 分步回退','',
    '选择与当前实装相符的一行。先执行 `enter`，核对目标模式和镜像后，另行执行 `write-once`。每个操作号只用一次。','',
    '| 实际状态 | 恢复后 | 操作参数 |','|---|---|---|']
for step,after,args in [('AB30 + TU03-HWC01','AB30 + TU03','undo-v02 vendor AB30 TU03-HWC01 TU03'),('AB30 + TU03','ROLE03B + TU03','undo-b01 boot AB30 TU03 ROLE03B'),('ROLE03B + TU03','ROLE03B + PHOTO25','undo-v01 vendor ROLE03B TU03 PHOTO25')]:
    lines.append(f'| {step} | {after} | `{args}` |')
    if step=='AB30 + TU03-HWC01':rollback=args
lines+=['','V02 回退命令如下。两条分别执行，中间核对 TWRP。其他回退将动词后的参数整体换为表中对应行。','',
        f'`python.exe -B -u .\\install7.py enter {rollback}`','',f'`python.exe -B -u .\\install7.py write-once {rollback}`','',
        f'若 Android 无法启动，按实际状态用同机有线恢复。V02 对应 `{V["TU03"][0]}`，在 TWRP 核对映射、卸载、分块与整包 SHA、回读。B01 对应 `{B["ROLE03B"][0]}`，在 bootloader Fastboot 核对 is-userspace=no、原机 A 槽、容量和供电。每步恢复后核验实际启动结果。']
(PROOF/'plan.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
print('plan ready')
