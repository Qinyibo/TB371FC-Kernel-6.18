# 26 单次上机与回退

机主在场，允许重启验证，禁止点灯和启动相机。只更新当前原机 boot_a。两包均为 31,666,176 B。

- 基底及回退件 BC12-0fc4c1ba.img 的 SHA-256 为 0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6。
- 候选 torch26/LED26-3b015743.img 的 SHA-256 为 3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a。
- 唯一变更为内嵌 DTB。基础树旧 d300 子节点移除，保留 @4 父节点，将已实装的 @5 放入静态树。保留默认关闭与 50 mA。对照动态叠加后所有其余节点属性完全相同，原内核、ramdisk 及 106 个模块未变。原高电平触发、充电、UG35 和 MEDIA32 均原样保留。

## 仅在明确决定回退后执行

先保留异常 90 秒现场。用实体键进入原机 bootloader Fastboot，在原台式机本机此目录的上一级，重新确认 BASELINE.md 的现场和安全条件。原机绑定来自本次写入前的本地随机盐摘要，不向外传。以下 PowerShell 仅恢复已核验的 BC12，结束后需复核 Android 双路、模块、A 槽成功、三分区回读。未在本轮实际回退。

```powershell
Set-Location 'E:\TB371FC-Repair-1219\native35-01a291a2-r3'
@'
import sys,json,time
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent/'build-01a291a2-r2'))
from fbguard import *
tag=json.loads(Path('torch26/.target-3b015743').read_text())
xs=devices()
chk(len(xs)==1,'one target')
s=xs[0]
f=fbcheck(s,tag)
p=Path('BC12-0fc4c1ba.img').resolve()
chk(p.stat().st_size==31666176 and sha(p.read_bytes())=='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6','BC12')
chk(devices()==[s],'transport')
with Path('torch26/.manual-rollback-once').open('x') as a:a.write(str(time.time()))
rc,out=call([FB,'-s',s,'flash','boot_a',str(p)],80)
print(out.replace(s,'[unit]'))
chk(rc==0 and out.count('Writing')==1 and re.search(r"Writing 'boot_a'\s+OKAY",out),'inspect')
chk(getvar(s,'current-slot')=='a' and getvar(s,'slot-unbootable:a')=='no','A')
chk(call([FB,'-s',s,'reboot'],12)[0]==0,'reboot')
sp.run([sys.executable,'-B','-u','../review-01a291a2/rejoin.py'],check=True)
'@ | python.exe -B -
```
