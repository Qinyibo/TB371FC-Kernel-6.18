from site8 import *
from pathlib import Path
owner()
f=E/'BASELINE.md'
old=f.read_bytes()
check(hashlib.sha256(old).hexdigest()=='0baec16ddf32a7d154a337b1dc8c5e3e8212a9aa2e3d435b40391553f7007025','prior changed')
with (PROOF/'before-08d.md').open('xb') as out:out.write(old)
assert (PROOF/'b01.attempt').read_text().endswith(B['W01'][2]) and not (PROOF/'b01.receipt.json').exists()
for item in [B['K2'],B['W01'],V['V11'],MEDIA]:local(item)
text=f"""# #08D 实装待核 · 2026-12-21 17:08 北京时间

同机 bootloader Fastboot 报告 boot_a 写入 W01 成功，重启后超过 90 秒未枚举。**尚无 Android 启动或分区回读收据。** 现场先核 USB、槽位、同机身份和镜像。V12 未写。vendor_a 与 system_a 最后已核为 V11、S03。原任务保留在 NEXT #08D。
- W01 目标 {B['W01'][1]} B，`{B['W01'][2]}`。
- K2 已验回退件 {B['K2'][1]} B，`{B['K2'][2]}`。单步回退按 `live-1221-01a2965a-w08/plan.md`。
- `live-1221-01a2965a-w08/device.log` 和 `b01.attempt` 为本次写入记录。原始基底备份 `before-08d.md`。待核期间，以下为写入前版本。

"""
new=text.encode()+old.replace(b'## '+bytes('当前','utf8'),b'## '+bytes('此前','utf8'),1)
tmp=PROOF/'pending-base.tmp'
tmp.write_bytes(new);check(f.read_bytes()==old,'concurrent change')
tmp.replace(f)
log('pending baseline sha256',hashfile(f))
