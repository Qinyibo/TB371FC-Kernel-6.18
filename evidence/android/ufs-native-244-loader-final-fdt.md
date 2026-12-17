# 244 同机引导对照和协作分支复核

2026-12-04，<DEVICE-SERIAL>，A 槽。

| 同机阳性对照 | 启动分区 | 运行时 `qcom,board-id` | 运行时 initramfs | 运行时 DTB SHA-256 |
| --- | --- | --- | --- | --- |
| 216 原厂 4.19 控制镜像 | `boot_a` | `b 0` | `0xae45a000` 至 `0xafffef5c` | `d3c4cb61193ffa8b0ed4cd7e592a6071b9ffbfddf027cbaf0f73dc0d796909fa` |
| 236 ACK 6.18.65 直启载荷 | `recovery_a` | `0 0` | `0xaf803000` 至 `0xafffe347` | `5d34d24742eb6fb9aabc9fabb7f4d180cd401b380d203c42752b39c4299175a1` |

216 在 24.422 秒经认证 ADB 读到普通启动标记。236 再次从只读机内 UFS 交接 Android init，临时使用 RAM metadata、data 和 misc。两轮均返回 Fastboot。恢复后 `boot_a` 整区为 `123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`，`recovery_a` 整区为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。测试机最终在 TWRP，电量 63%。双阳性记录提供设备树和内存布置对照。普通 ACK 路径失效时的最终设备树仍未取得，表中差异目前没有因果结论。

原始记录在 `D:/capture/test-244-loader-final-fdt/`，两子目录各有 `runtime.dtb`、返回及恢复证据和 USB ETW。

## 协作成果及复用边界

协作分支 `collab/ack618-usb-bugfix` 复核至 `6f84e380078426c8d4bc3cd38118041ef85c3e47`。`2f208c7` 在 device01 上从 `recovery_a` 进入 R108，再 kexec 同一 ACK 6.18.65。USB NCM 上的 NBD 从主机供应 system、vendor 和 data，真机取得 `sys.boot_completed=1`、设置向导和 Mesa FD650。`6f84e38` 按实物画面修正确认了 120 Hz 面板时序。

首选复用 120/60 Hz 面板参数、面板跟随模式下的触控固件探测修复和 Mapper 依赖兼容改动，在当前分支按原有设备逐项验收。USB NCM/NBD 保留为无需 TF 的开发和诊断路径。`1435fa4` 的 80 MiB no-map 来自 device01 的 kexec 内存实验，需要以本机运行时设备树和 RAM 布局复核。机内 UFS 路线的剩余验收是普通 `boot_a` 冷启动和持久加密数据卷。
