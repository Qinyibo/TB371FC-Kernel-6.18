# TB371FC recovery 重启循环 · 2026-11-26

当天首次开工核对上游 6.18 分支 `9ae8564`、协作分支 `99043a6` 和第一阶段 Issue。依据操作者的新要求，当天后续移植任务沿用该检查结果，完成测试后保留当前测试镜像。

## 定位结果

用户报告屏幕停在 Lenovo 标志并反复重启。这个 headless recovery 候选不会拉起 TWRP 界面。短暂的 recovery ADB 只证明 init 跑到采集阶段。主机读到多个不同 boot ID，证实设备持续重启。

加入 `watchdog_v2.enable=0` 后仍重启。命令行已在运行时生效，且应用侧看门狗的初始化日志消失。候选 `d62534aa948e293859152f93172210119a6346943c5d2703287730584e364633` 的镜像区段真机读回一致。USB 掉线期间未发出计划的暖重启命令。

主机通过 `/dev/kmsg` 流抓到重启前最后一段运行日志。QCA6390 的 CNSS 在约 11.6 秒开始请求 `qca6390/amss20.bin`，ueventd 在各固件路径均未找到文件。约 21.7 秒，CNSS 报告 `TIMEOUT(3)`，随后 `subsystem_restart_dev()` 为 WLAN 请求 `restart_level = SYSTEM`。原始证据保存在 `artifacts/2026-11-26/twrp-early-marker/reset-window-kmsg.txt`。

## 对照候选

新候选保留同一 #789 内核、ramdisk、recovery DTBO 和应用侧看门狗参数，只在 recovery 的三个基底 DTB 中将 `/soc/qcom,cnss-qca6390@b0000000` 标为 `disabled`。预期正常系统和后续 6.18 Wi-Fi 实验仍使用各自的 DTB。构建脚本逐份核对 CNSS compatible 及写后状态。

- 候选 `twrp-reader-early-marker-wdt-wlan-off.img`
- SHA256 `133018823299aeda1214b66d419345e393b6d57eb9848d2a0d3e74f0674e87b1`
- 验收以运行时 FDT 的 CNSS 状态、跨越原 21.7 秒重启点仍为同一 boot ID，以及没有 WLAN 发起的系统级重启为准。若 recovery 稳定，再做一次可归属的暖重启 pstore 对照。

## 对照实测与当前状态

在同一台 `spinel`、A 槽的 `recovery_a` 写入对照。镜像区段读回 SHA256 与候选一致；运行时 FDT 确认 CNSS 为 `disabled`。同一 boot ID `e4c529a4-2787-45b4-a1fc-cdbf6825e95d` 在开机 36.36 秒仍可访问，超过此前约 21.7 秒的重启点，且 dmesg 未出现 WLAN 的 SYSTEM 重启请求。该对照仅改动 recovery 中的 CNSS 节点，支持缺固件后 CNSS 触发循环重启的归因。

在该会话写入一次唯一的 `TB371FC-MANUAL-*` 标记，并从当次 dmesg 校验。主机随后发出一次 `adb reboot recovery` 并确认断开。首份回读快照 boot ID 为 `6693abc4-cc57-484b-aaba-2ea8f4f04e8a`，PMIC SID0 确认暖启动，pstore 已挂载但目录为空。运行时 FDT 与 `/proc/iomem` 均确认 ramoops 布局仍为 `0x27e000000` 起始、2 MiB 总长、1 MiB console。标记已进入上一轮 dmesg，尚不能据此判定它写入了哪段底层 console RAM，或该 RAM 是否被复位链保留。

暖重启后的同一 boot ID 在 58.20 秒仍可通过 ADB 读取。按操作者要求保留禁用 CNSS 的测试 recovery。下一步是验证 reset 前的底层 console 内容或借助 UART 捕获更早的日志，再选择 R108 到 6.18 的可观测路径。#789 内建配置确认 `CONFIG_KEXEC` 和 `CONFIG_DEVMEM` 均未启用。
