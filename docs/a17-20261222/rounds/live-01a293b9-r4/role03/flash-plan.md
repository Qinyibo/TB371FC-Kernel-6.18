# #03 数据角色切换单次实机计划

原台式机，机主在场，原有刷机授权。只写当前平板 boot_a，USB 直连，常规 A 槽启动。禁止切槽、写其他分区、解锁、主动换角色、改电源策略。机主自行处理必要的界面交互。

| 版本 | 字节 | SHA-256 |
| --- | ---: | --- |
| 实装基底兼回退件 LED26-3b015743.img | 31666176 | 3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a |
| 候选 ROLE03-97b50ce6.img | 31670272 | 97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40 |
| 锁定 PHOTO25 vendor_a | 110546944 | af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515 |
| 锁定 MEDIA32 system_a | 1330266112 | c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf |

唯一变更为 ramdisk 里的 lib/modules/tcpm.ko，原模块 Build ID 63c9531af271c57863226622bf2bec6b7ca2a27c，新模块 004854c2a0a82308ffac9bbb236a74aaca1c14fe。保留原内核、DTB、QMP01、PMIC、PS5169、其他模块及固件。主机模拟结果见 test.log，完整打包验证见 pack.log。版本校验见 manifest.json。模块中 UFP 按协议继续发现，等 DFP 再让伙伴驱动自动发起 Enter Mode，DR_SWAP 在接受发送或换角失败时走已有错误恢复流程。

## 操作和回退

本地 device03.py 的 check 只检查，enter 只进入 bootloader 做 getvar，write-role03 仅在复核通过后使用一次。核对 A 当前且成功、可启动，retry 至少 4，已解锁，is-userspace=no，boot_a 容量 100663296。电量至少 10%，电压至少 3650mV，温度、现场、双路、操作权和哈希复核。每次写前，确认无其他操作。遇异常至少保留 90 秒现场，不自动重刷。重启后有线一上线就动态恢复已有 TLS 并核同机、同次启动及 adbd。检查三个分区、服务、实际角色和显示。

若明确决定回退，先重新核对现场、安全条件、同机身份、任务归属及 BASELINE.md。断开扩展坞供电，确认安全断开后用实体键进入同机 bootloader Fastboot，直连原电脑。以下命令仅用于本轮回退，核对目标后只写回 E:\TB371FC-Repair-1219\native35-01a291a2-r3\torch26\LED26-3b015743.img。保留本地绑定和一次性标记，禁止公开或重复调用。

```powershell
Set-Location -LiteralPath 'E:\TB371FC-Repair-1219\live-01a293b9-r4\role03'
& '<HOST_HOME>\AppData\Local\Programs\Python\Python312\python.exe' -B -u .\device03.py manual-return-led26
```

回退后复核启动、双路、A 槽、三个分区、原模块 ID 和服务。若任何结果异常保存现场并停止写入。
