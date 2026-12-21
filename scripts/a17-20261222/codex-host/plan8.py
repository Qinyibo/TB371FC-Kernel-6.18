from install8 import *
owner()
steps=['b01 boot K2 V11 W01','v01 vendor W01 V11 V12','undo-v01 vendor W01 V12 V11','undo-b01 boot W01 V11 K2']
s=['# #08D · 无线唤醒实装与回退','', '机主要求原生硬件唤醒并授权本次刷写。原台式机，A 槽。保持 S03、其他分区及用户数据。每次一个分区，按真实收据选择正向或回退，每步独立核验。','',
'W01 保持 K2 内核、其余 105 个启动模块、固件和加载顺序，更新 ath11k.ko 与 Wi-Fi 端点 DT 属性 wakeup-source。WR01 对照按字节一致，候选 6904 个版本 CRC 通过。V12 在 V11 的 698 项上只加 etc/wifi 和 wpa_supplicant_overlay.conf。','', '| 镜像 | 文件 | 字节 | SHA-256 |','|---|---|---:|---|']
for k,(f,n,h)in [*B.items(),*V.items(),('S03',MEDIA)]:
    local((f,n,h));s.append(f'| {k} | `{f.relative_to(E).as_posix()}` | {n} | `{h}` |')
s+=['',f'操作目录 `{W}`。按 BASELINE.md 先验 Android 现场和回退件。enter 核当前三个镜像并切入目标模式，boot_a 仅同机 bootloader Fastboot，vendor_a 仅同机 TWRP。等 READY 后单独执行对应的 write-once。每步检查回读、A 槽、USB 与已配对 TLS、硬件服务和实际模块。异常保留现场 90 秒，依据现场和 .attempt、收据判断，避免重复发送。']
for step in steps:
    op,kind,b,v,n=step.split()
    data=brief(b,v,n,kind,op)
    prior=b if kind=='boot'else v
    s+=['',f'## {"回退"if op.startswith("undo")else "实装"} {kind}_a · {prior} → {n}','',f'`python.exe -B -u install8.py enter {step}`','',f'`python.exe -B -u install8.py write-once {step}`']
s+=['','若启动异常，原机物理恢复后先核同机、供电、A 槽及镜像。恢复 W01 对应的 K2 时，在 bootloader 核 is-userspace=no 后使用以下命令。V12 的回退为 V11，在同机 TWRP 先核映射、基底和未挂载状态，分片并整包核验后写入和回读。','',f"`& '{FB}' -s $VerifiedSerial flash boot_a '{B['K2'][0]}'`"]
with (PROOF/'plan.md').open('x',encoding='utf8')as f:f.write('\n'.join(s)+'\n')
print('rollback and steps verified')
