# TB371FC 最近实装 · #23

## 当前 · 2026-12-21T12:40:55+08:00 · v01
- boot_a ROLE03B，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7，live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img
- vendor_a TU03，110546944 B，67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba，live-1221-01a2965a-r6/vendor-tu03/vendor-TU03-67f179d5.img
- system_a MEDIA32，只读，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515，native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img。仅按实机状态和当次授权使用。单变量、单分区，异常不自动重刷。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。系统默认 Turnip 已实装。10 组视频 26 次回读均无透明像素，未加载测试驱动。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v01.receipt.json、stock-ROLE03B-TU03-1797828106645573200.json 及 device.log。历史记录中的当前状态不再适用。

# 历史基底 · 2026-12-20

当时 vendor_a 为 PHOTO25，110546944 B，af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515。native35-01a291a2-r3\photo26\vendor-PHOTO25-af1fdf65.img。在 CAM26 上只改相机服务，保留权限与手电筒回调。机主实测首次对焦和后摄强制补光正常，成片清晰度另查。TWRP 和 Android 已核验、双路和 A 槽成功，详见 native35-01a291a2-r3\photo26\write.log、post-recheck.log、flash-plan.md。PHOTO25 验收时 boot_a 为 LED26、system_a 为 MEDIA32。当前 boot_a 见下方实装记录。

PHOTO25 回退件 vendor_a 为 CAM26，110542848 B，95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76。native35-01a291a2-r3\cam26\vendor-CAM26-95b8b7ed.img。仅更新相机服务、ueventd 对实际亮度节点的归属和 sysfs_leds 标签。TWRP 与 Android 精确回读、A 槽成功、双路、服务、后摄有灯前摄无灯、默认关闭、UID 1047 可写和 shell 不可写均验证。保留 UG35 的 USB 与 fstab，boot_a 仍为 LED26，system_a 保持 MEDIA32。证据与回退见 native35-01a291a2-r3\cam26\write.log 和 flash-plan.md。

CAM26 回退件 vendor_a 为 UG35，110538752 B，ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5。build-01a291a2-r2\images\vendor-ug35.img。保留 FS48 的 fstab，仅更新 USB Gadget 服务、rc 与对应策略。双份 GPT、TWRP 与 Android 均已核验。证据见 build-01a291a2-r2\35-write.log。UG35 与 NET35 合用，RNDIS 和 RNDIS+ADB 已通过实机 USB 网卡绑定 DNS 与 HTTPS。下列 FS48 是 vendor 回退件。system_a 保持 MEDIA32。

当时实装 boot_a 为 ROLE03B，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7。live-01a293b9-r4\role03b\ROLE03B-a9b5dd84.img。仅替换 ROLE03 中的 tcpm.ko，Build ID 480161bf5934e429c36a32caeffb575abcfb5a4a。受电切主机后在发起伙伴发现前核实际 USB 角色，避免与 DWC3 复位交错。内核、DTB、充电、QMP01 及其余模块保持原样，vendor_a PHOTO25、system_a MEDIA32 锁定。已核原机 A 槽 successful、三个分区按精确字节回读、USB 与已配对 TLS、17 项服务及双向各 128 MiB 数据校验。直连速率 High-Speed。2026-12-21 #03 同次启动两轮已验：供电坞正反两面均枚举 480 和 10000 Mbps 下游 Hub，DP 配置成功；先断电再拔坞，正反向回原电脑线均自动回连，adbd 713 未重启，EP0 双向正常，各轮双向 16 MiB 校验通过。见 live-verify.log。此项仅验回连，不证明直连 USB 3.x 或外屏实显。证据见 live-01a293b9-r4\role03b\flash-plan-b.md、write.log、boot-verify.log、stream-check.json 和 post-stable.log。

ROLE03B 回退件 boot_a 为 ROLE03，31670272 B，97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40。live-01a293b9-r4\role03\ROLE03-97b50ce6.img。在 LED26 上只替换 tcpm.ko，Build ID 004854c2a0a82308ffac9bbb236a74aaca1c14fe。保留 PHOTO25 与 MEDIA32。首次 Fastboot 重启未见 ADB，机主反馈黑屏后按组合键进入 TWRP。TWRP 与 Android 回读三分区一致，正常重启后 A 槽 successful，双路与 17 项服务已核。首次黑屏原因未定。已有供电坞实测，机主确认不再反复响，但 QMP 进入 DP 时超时，断坞后 EP0out 未启用，有线未自动回连，常规重启恢复。见 live-01a293b9-r4\role03\flash-plan.md、recheck.log、android-after.log。

ROLE03 回退件 boot_a 为 LED26，31666176 B，3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a。native35-01a291a2-r3\torch26\LED26-3b015743.img。仅修正 BC12 设备树的闪光灯归属，内核、ramdisk、所有模块与充电策略不变。@4 错误子节点、重复探测及 overlay 警告已消失，@5 识别 18/04，默认关闭，上限 50mA。已验 A 槽成功、三分区回读、双路。见 native35-01a291a2-r3\torch26\write.log、flash-plan.md。CAM26 已处理该节点权限及手电筒状态通知。

LED26 回退件 boot_a 为 BC12，31666176 B，0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6。native35-01a291a2-r3\BC12-0fc4c1ba.img。在 NET35 上仅更新 ACK Image.gz、tcpm.ko、qcom_pmic_tcpm.ko。保留 07 高电平 DTB、UG35、MEDIA32 和其余 104 个启动模块。已验 A 槽成功、三分区实际长度回读、双路、两个新模块 ID、画面正常、电脑冷启动识别 SDP 与 vivo USB-A 自动识别 DCP。证据见 native35-01a291a2-r3\attach-write.log 和 attach\manifest.json。不可用旧 10B、07 或 NET35 直接叠加新项目。回退前按现场状态复核本次 attach\flash-plan.md。

本次已验回退 boot_a 为 NET35，31662080 B，61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce。native35-01a291a2-r3\NET35-61f23819.img。仅更新 07 内的 ACK 内核，保留 DTB、ramdisk、全部 106 个启动模块和 UG35。实机 07 中断仍为 level。A 槽启动成功、三分区逐长度回读一致。证据见 native35-01a291a2-r3\net-write.log。

上一已验回退 boot_a 为 07-level，31657984 B，5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0。build-01a291a2-r2\images\07-level-boot.img。在 10A 上只将内嵌 DTB 的 SPMI 父中断 PDC 1 恢复为原生高电平触发，内核和 ramdisk 不变。已回读、双路和 A 槽 successful。证据见 build-01a291a2-r2\07-write.log。后续候选不得覆盖此修复，旧 10B-boot.img 仍是边沿触发，禁止直接刷。

上一步 boot_a 10A，31657984 B，07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da。build-01a291a2-r2\images\10A-boot.img。原内核与 DTB 不变，仅换 qcom_pmic_tcpm.ko。Android 与 A 槽成功、启动模块 ID、三分区精确回读和 USB 电脑口通过，详见 build-01a291a2-r2\10A-实测.md。下列 QMP01 仍是原始回退基底。

仅供查证。实机当前状态需重新确认。以下 SHA-256 均按精确字节长度计算。

- boot_a QMP01，31657984 B，3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6。E:\TB371FC-Recovered-20261217\boot-qmp01-31657984.img
- vendor_a FS48，110534656 B，ab5ab0c527552939f5d7fb468c6e30685f53ce3672b3dd4caaf03832c1526066。handoff-20261219\fs48\vendor-fs48.img
- system_a MEDIA32，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。E:\TB371FC-Recovered-20261217\system_a.img。禁止写入。
- FS48 成果见 handoff-20261219\fs48\evidence\long-verify.txt。旧 RECOVERY.md 中写入步骤是历史记录，本次不重放。用户备份仅在台式机本机，不得上传或迁往共享目录。

开发时单变量、单分区。同机身份、物理直连、A 槽 active 和 successful、retry 至少 4、解锁、正常温度供电、至少 10% 和 3650mV，均须刷前实时核对。明示基底、新包、回退件的 SHA-256、大小、差异和可执行回退命令。由 Codex 在本机逐项核验，符合最新授权才可操作。boot_a 仅 bootloader Fastboot，is-userspace=no，容量 100663296 B，空打包和解包回核。vendor_a 仅同机 TWRP，在 tmpfs 按 32 MiB 分块续传，整包核对后写入，精确字节回读一致。上限 580661248 B，0 unlabeled。禁止半包写入。

复跑适用的完整门禁，核最终配置、DTB、固件、加载次序、模块 CRC 与 Build ID、ELF 依赖、16 KiB 对齐、VINTF、rc、权限与标签。4 KiB 仅限已核准的 26 个具体专有件和对应哈希。异常 90 秒窗口保留现场，禁止自动重刷。完成后确认启动成功、双路、各 HAL 和目标应用实际使用，保留失败日志和恢复证据。旧脚本只能审阅，不能当作本轮授权。
