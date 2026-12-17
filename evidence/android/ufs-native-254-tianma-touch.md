# 254 · 机内 UFS 诊断载荷恢复天马触控

2026-12-05 00:17–00:20，北京时间。<DEVICE-SERIAL>，解锁 A 槽。253 真机能显示 Android，事件设备只有三颗实体键。253 的启动归档已包含 nt36523_ts.ko，且 SPI 触控 DT 节点在位，首阶段脚本未加载该模块，归档中也缺天马触控固件。

254 保留 253 的 ACK Image、DTB、命令行和其余 initramfs。只在 KTZ8866 与面板模块装载成功后装载归档原有 nt36523_ts.ko，并加入该面板已经验证的 novatek_ts_tm_fw_6.bin。归档原模块的 61 项导入 CRC 与现用 ACK 全部一致。历史 161 构建的旧模块至少有 spi_sync 不匹配，未使用这份历史二进制。

- test-254.img 为 26,951,680 字节，SHA-256 为 4e4e4bc5a4e62dfdf3a52906d5ff63cddbaa08e6d1c65804ff6f74c564312de4。
- 归档 nt36523_ts.ko SHA-256 为 f61669c7b6531da3b579123cde055b11c8f3093500003f02cb3976bb1931b312。固件 245,760 字节，SHA-256 为 9e8642c6c0d2f27a99d64e318b9fefa41c507356008ead7c15bc4aba18c36574。
- 实测内核 9.334066 秒和 28.657189 秒两次报告 touch ready，FW 0x1A，PID 0x6068，ABS 18400×29440。Android 49.02 秒读到 sys.boot_completed=1。dumpsys input 识别 NVTCapacitiveTouchScreen。
- 认证 ADB 对 event3 取证，触控原始日志有 30 次 BTN_TOUCH DOWN 和 30 次 UP，816 次 X 与 919 次 Y 坐标上报，实测 IRQ 累计到 1349。touch-events.txt SHA-256 为 398c19d790cea35919c501c405568f47ce6ad42ef0cf5235f2a6e54150b0415f。四角坐标和息屏后的触摸恢复待验证。
- 中途 ADB 短暂断开，以相同 boot ID 恢复。取证脚本随后接受了同一启动的 104.85 秒快照，完成采样并成功请求 reboot bootloader。CDC 113.337 秒记录 Android init 进入 reboot-bootloader。之后 Fastboot 恢复原 TWRP。该次回退是主机主动触发。
- Wi-Fi 未通过。候选未接入 Wi-Fi 早期模块加载，日志也未见 ath11k 绑定或 wlan0 证据。159 的同机关联与 DHCP 证据可作为复用对照，需按当前 DT、模块和 vendor HAL 重新验收。

最后是原 TWRP，A 槽，63%。boot_a 整区 SHA-256 123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626，recovery_a 整区 SHA-256 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7。原始镜像、装载改动、CDC、USB 与触控采集留在 D:/capture/test-254-ufs-touch/。
