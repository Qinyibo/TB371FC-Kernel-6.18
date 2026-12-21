# PHOTO25 验证与回退

仅更新当前 A 槽 vendor_a 的相机服务，不写其它分区。LED26、灯节点上限 50 mA、ueventd、SELinux、USB 和充电原样保留。无自动拍摄、录音、录像或点灯。

| 项目 | 长度 | SHA-256 |
|---|---:|---|
| 原件及回退 CAM26 | 110542848 | 95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76 |
| 候选 PHOTO25 | 110546944 | af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515 |

Vendor 仅一个文件差异。相机服务在原源码上包含拍照与对焦两个可分离补丁，分别通过离线测试。已验空包一致、重复构建及打包一致、依赖、对齐和全部 696 个节点。原系统与启动镜像回读仍须匹配。先保留失败现场，禁止自动重试。仅明确决定回退时，核实原机、A 槽、安全条件和授权后手动进入 TWRP，在本机执行下方命令。命令仅处理此前已完整写入并校验的 PHOTO25。

```powershell
Set-Location 'E:\TB371FC-Repair-1219\native35-01a291a2-r3'
python.exe -B -u .\photo26\action.py restore-95b8b7ed-from-twrp
```
