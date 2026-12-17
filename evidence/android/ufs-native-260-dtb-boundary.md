# 260 · 普通启动的设备树边界

2026-12-05，北京时间。<DEVICE-SERIAL>，解锁 A 槽。以 [259 阳性对照](ufs-native-258-autostart.md#259--普通启动入口对照) 为基线。把 1,609,491 字节的三份原厂 DTB 替换为 240 在 recovery 路径使用的 114,678 字节 ACK DTB。内核、对应的入口标记、原厂 ramdisk、命令行和其他 boot v2 字段逐字节保持一致。重新计算 DTB 长度和镜像 ID，两份镜像均为 100,663,296 字节。

| 产物目录 `D:/capture/test-260-ack-dtb-only/` | SHA-256 |
| --- | --- |
| `test-260-ack-dtb-0.img` | `cc47d2318ca42e0c09abb04c3c7202cd87f8a705d9c579737d55d2c0e50e09bc` |
| `test-260-ack-dtb-4.img` | `33622e27dcd728781e3a6d3d4b49c6cc6d9d28a055a35ca454845721c4dff6c9` |
| 240 ACK DTB | `90cc9c19e0a405d4e76e716c87f4b6f9f9fee35b50825fef3c8fe73a8d0b1540` |

| 普通 boot_a 候选 | 0 秒标记首次回 Fastboot | 4 秒标记首次回 Fastboot | A 槽重试 |
| --- | ---: | ---: | --- |
| 259 原厂三份 DTB | 117.932 秒 | 145.563 秒 | 两轮皆 7 → 0 |
| 260 单份 ACK DTB | 14.870 秒 | 14.918 秒 | 两轮皆 7 → 6 |

四轮均未出现 ADB，CDC 均为 0 字节。使用同一 USB 端口的 USBHUB3 事件 43 与 Fastboot 重启应答计时。换 DTB 后，28 秒量级的入口标记效应消失，退回原先的单次重试形态。这直接把问题收敛到设备树相关路径。260 仍缺少失败现场的最终 FDT 或 ABL 日志，无法断言在选择、覆盖还是极早期内核阶段中止。

260 每轮只写 `boot_a`。独立原 TWRP 实测读回写入的候选，之后刷回原 `boot_a`。两轮最终 `boot_a` 整分区 SHA-256 均为 `123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`，原 `recovery_a` 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。

## 原厂覆盖层对照

- 原厂第一个 DTB 与当前 ACK DTB 根节点的 `qcom,msm-id` 都为 `164 20001`（十六进制），`qcom,board-id` 都为 `0 0`，都无 `qcom,pmic-id`。原厂根兼容为 `qcom,kona`，ACK 为 `lenovo,tb371fc qcom,sm8250`。
- 从同机原 `dtbo_a` 的已校验备份抽取实测普通启动选中的索引 2。其 `qcom,board-id` 为 `b 0`，包含 88 个 fragment、128 个外部引用。原厂第一个 DTB 用 `fdtoverlay` 成功合并。260 的 ACK DTB 没有 `/__symbols__`，应用同一覆盖层返回 `FDT_ERR_NOTFOUND`。260 的 GPIO 保留范围仍为 `1c 4`，`wakeup-parent` 引用为 `76`。
- 参考 Qualcomm 派生 ABL 的普通启动实现会选择基础 DTB，并在需要时合并实体 DTBO。该实现的“精确匹配”还依赖 SoC、板型、子型、foundry、PMIC 和 SoftSKU 等匹配条件。单改 `qcom,board-id` 无法证实会走精确匹配分支。该参考源码不是本机出厂 ABL。 [BootLinux](https://raw.githubusercontent.com/SHIFTPHONES/android_bootable_bootloader_edk2/sos-3.x/QcomModulePkg/Library/BootLib/BootLinux.c) · [LocateDeviceTree](https://raw.githubusercontent.com/SHIFTPHONES/android_bootable_bootloader_edk2/sos-3.x/QcomModulePkg/Library/BootLib/LocateDeviceTree.c) · [匹配字段定义](https://raw.githubusercontent.com/SHIFTPHONES/android_bootable_bootloader_edk2/sos-3.x/QcomModulePkg/Include/Library/LocateDeviceTree.h)

旧 196 在不同 ACK 镜像上写入保留配对元数据的空 DTBO，也约 15 秒回 Fastboot。它未能证明原厂覆盖层是唯一根因。260 与 261 保持实体 `dtbo_a` 原样。[196 实机记录](ufs-native-195-196-dtbo.txt)

## 261 · 单份原厂 DTB 对照

基于 259 的 4 秒标记镜像，只保留原厂三份 DTB 中由同机普通 4.19 路径实测选中的首份。它为 538,819 字节，其字节完全保留。其余两份 DTB 从容器中移除。Image、ramdisk 和其他 boot v2 字段一致。镜像为 `D:/capture/test-261-stock-first-only/test-261-stock-first-4.img`，SHA-256 `c2e2b3c559954313e9ed1b9eace119d1dab4506fc103dcac7ce8e6d9424e9b06`。

同端口 ETW 145.777 秒回 Fastboot，A 槽重试 7 → 0，CDC 0 字节、无 ADB。与 259 的三份原厂 DTB、4 秒标记的 145.563 秒一致。单份 DTB 的包格式、条目数以及另外两个原厂 DTB 可从当前排查移出。原厂第一份 DTB 的内容以及 ABL 处理这个内容的方式仍是有效变量。

只写 `boot_a`。已直接恢复原镜像，A 槽复测可启动、重试 7，B 槽三项状态未变。最后在原 TWRP（电量 62%）核对 `boot_a`、`recovery_a` 及实体 `dtbo_a` 三者整分区摘要均匹配已知原厂备份。[打包器](../../tools/ack-workflow/pack-stock-envelope-entry-control.py)

## 262 · 复用 260 镜像，独立替换覆盖层

复用已回读过的 260 四秒标记镜像，字节保持不变。临时将同机 A 槽 `dtbo_a` 换成 195/196 的 24 MiB 空覆盖表，仍保留原 14 条的板型等配对元数据。空覆盖表的 SHA-256 为 `b0b3c88c2ceb7508d67e32ccc9ab2ca21457d75d4753d9b0b2e0ceacc3410b59`。离线用完全相同的 260 DTB 逐一应用 14 条覆盖，规范化后内容均等同原 ACK DTB。先重启到原 TWRP，整区回读空覆盖表和两份原启动镜像，身份、槽位、电压和尺寸均通过检查。

由普通 `boot_a` 启动后，14.94 秒首次在同一 USB 端口登记 Fastboot，重试 7 → 6，CDC 为 0 字节、无 ADB。与原厂覆盖表时的 14.918 秒一致。这证明换成这份离线可合并的空覆盖表不足以恢复入口信号。没有从失败链路直接读到本机 ABL 选中的条目，因此也无法断言 ABL 实际合并了空表。原始记录在 `D:/capture/test-262-neutral-overlay-ack-dtb/`。

262 先恢复 `boot_a`，再恢复原厂 `dtbo_a`。原 TWRP 已整分区回读三份原厂镜像，`boot_a` 和 `recovery_a` 同上，`dtbo_a=d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17`。设备停在原 TWRP，A 槽。

## 接续定位

同一 ACK 在原厂设备树上有入口阳性；ACK 设备树在真实与空覆盖表下都无入口标记响应。下一次应取得 ABL 的选树/改写结果或一个独立的更早标记，避免重复替换打包头和覆盖层。离线另确认原厂基础树的 `/memory/reg` 是零占位，ACK 的 `/memory@80000000/reg` 列有完整 RAM 区间，二者均能由 libfdt 读取为 `/memory`，根节点地址和长度均用两格，均有 `/chosen`。公开参考在引导时读取物理 RAM 表并替换 `/memory/reg`。这是本机 ABL 改写流程的待验证差异，现有证据无法归因。[UpdateDeviceTree](https://raw.githubusercontent.com/SHIFTPHONES/android_bootable_bootloader_edk2/sos-3.x/QcomModulePkg/Library/BootLib/UpdateDeviceTree.c)
