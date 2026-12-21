# #03 第二次实装 · ROLE03B

机主已授权完成应用测试后无人执行刷写，已确认 Pad 使用原台式机实体线。只允许一次 bootloader Fastboot 写 boot_a。全程静默，不解锁，不开启任何相机、音频、闪光或强制 USB 切换，不接坞。保留 A 槽。其余分区全部只读。

| 用途 | 文件或分区 | 精确字节 | SHA-256 |
|---|---|---:|---|
| 当前基底及回退 | ../role03/ROLE03-97b50ce6.img | 31670272 | 97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40 |
| 唯一候选 | ROLE03B-a9b5dd84.img | 31666176 | a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7 |
| 锁定 PHOTO25 | vendor_a | 110546944 | af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515 |
| 锁定 MEDIA32 | system_a | 1330266112 | c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf |

镜像唯一区别是 lib/modules/tcpm.ko，Build ID 由 004854c2a0a82308ffac9bbb236a74aaca1c14fe 改为 480161bf5934e429c36a32caeffb575abcfb5a4a。当受电双角色端口已经在 PD 上切主机，向伙伴发起发现前读取 USB 角色；未就绪时使用原生发现重试机制，到达原生角色超时上限后报错并停止这次发现。重置时取消待发现请求和计时。原有内核、DTB、QMP01、充电、其他 105 个模块、固件、加载次序和文件元数据均保留。只增加原内核已有的 usb_role_switch_get_role 导入，CRC 为 0xff42c374。空包、两次重打包、解包、6903 项 CRC、192 项角色测试和 1024 组发现路径通过，见 pack.log、ns-check.log、manifest.json、test.log 和 discovery.log。

首次派生构建已产出相同模块但隔离挂载清理报忙，未采用该次退出状态作为成功。独立构建由专有命名空间退出统一释放，复核挂载为空、原树哈希一致、模块与前三次一致，退出 0。

## 现场与回退

用 device03b.py 的 check 校验同机同次启动及双路、USB 默认供电及数据通道、无 DP、原机槽位、泵禁用、正常温度、电量至少 10%、电压至少 3650mV、三分区及模块、17 项服务。enter 仅进入 bootloader 做只读核查。写入前重新核原机、已解锁、is-userspace=no、A 成功可启动、retry 至少 4、boot_a 大小 100663296、供电和校验。旧工具可能在发送前报告 fetch:super 为 unknown command。仅当与历史只读探测信息完全相同、命令退出码 0、发送大小匹配且唯一一次目标写入和完成标记均正确时才可正常重启。异常保留 90 秒现场，绝不自动重刷。

回退只供明确决定恢复、重新通过现场和授权检查后执行。确认仍为本次原机、A 槽和任务归属。保持实体直连，在原机 bootloader Fastboot 下，复核 BASELINE.md 所列温度、供电、槽位及解锁等条件。以下命令按原绑定与文件哈希仅恢复 ROLE03，然后核双路和实际回读。任何准入不满足时停止，不清除标记或绕过检查。

```powershell
Set-Location -LiteralPath 'E:\TB371FC-Repair-1219\live-01a293b9-r4\role03b'
& '<HOST_HOME>\AppData\Local\Programs\Python\Python312\python.exe' -B -u .\device03b.py manual-return-role03
```
