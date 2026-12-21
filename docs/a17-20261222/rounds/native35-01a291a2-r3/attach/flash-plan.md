# BC12 单次上机单

机主已允许刷入，确认另一台电脑停止，现场连接电脑可看开机。仅操作当前已核对原机 boot_a，禁止自动重试、自动回退和切槽。AOSP 17，旧系统、Vendor 和用户数据不变。2026-12-20。

| 用途 | 本目录上一级的镜像 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| 当前基底和回退件 | NET35-61f23819.img | 31662080 | 61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce |
| 待验 | BC12-0fc4c1ba.img | 31666176 | 0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6 |

只变更 Image.gz、tcpm.ko、qcom_pmic_tcpm.ko。本次启动模块合计 106，另有 15 个 Vendor 模块。内嵌设备树、充电保护、系统、Vendor 均保持。重打空包相同，重复打包相同。21,747 条原接口不变，增加 tcpm_register_port_bc12 一项。见 attach-host.log、attach-pre.log、attach-pack.log 和 manifest.json。

## 仅在明确决定回退后执行

先保留异常 90 秒现场。用实体键进入原机 bootloader Fastboot，在原台式机本机此目录的上一级，重新确认 BASELINE.md 的现场和安全条件。原机绑定来自本次写入前的本地随机盐摘要，不向外传。以下 PowerShell 仅恢复已核验的 NET35，结束后需复核 Android 双路、模块、A 槽成功、三分区回读。未在本轮实际回退。

```powershell
Set-Location 'E:\TB371FC-Repair-1219\native35-01a291a2-r3'
@'
import sys,json,time
from pathlib import Path
sys.path.insert(0, str(Path.cwd().parent/'build-01a291a2-r2'))
from fbguard import *
tag=json.loads(Path('attach/.target-0fc4c1ba').read_text())
xs=devices()
chk(len(xs)==1,'one target')
s=xs[0]
f=fbcheck(s,tag)
p=Path('NET35-61f23819.img').resolve()
chk(p.stat().st_size==31662080 and sha(p.read_bytes())=='61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce','NET35')
chk(devices()==[s],'transport')
with Path('attach/.manual-rollback-once').open('x') as a:a.write(str(time.time()))
rc,out=call([FB,'-s',s,'flash','boot_a',str(p)],80)
print(out.replace(s,'[unit]'))
chk(rc==0 and out.count('Writing')==1 and re.search(r"Writing 'boot_a'\s+OKAY",out),'inspect')
chk(getvar(s,'current-slot')=='a' and getvar(s,'slot-unbootable:a')=='no','A')
chk(call([FB,'-s',s,'reboot'],12)[0]==0,'reboot')
sp.run([sys.executable,'-B','-u','../review-01a291a2/rejoin.py'],check=True)
'@ | python.exe -B -
```
