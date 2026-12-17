# 257 · 机内 UFS 合并验收

2026-12-05，北京时间。TB371FC <DEVICE-SERIAL>，解锁 A 槽。原厂 ABL 从 `recovery_a` 直启 ACK 6.18.65。Android 的 system/vendor 来自机内 UFS，数据卷为加密 RAM 测试卷。启动无需 TF 卡或主机提供 Android 镜像。

| 产物 | 大小 | SHA-256 |
| --- | ---: | --- |
| `D:/capture/test-257-ufs-collab-bundle/test-257.img` | 26,951,680 B | `f6b379e65ca011b30b1d09953788f39f5259a61a94119695525a23442b6e76bc` |
| `board.dtb` | 115,666 B | `88bb8e0325517c935c34966e22dc57f435a0f2037fef56f2e122d027dce748d6` |

255 的内核和模块原样复用，镜像已包含 QCA6390、天马触控、实体键以及 60/120 Hz 面板配置。将协作分支 `1435fa4` 的 `0x1d3000000–0x1d7fffffff` 共 80 MiB 设为 `no-map`，去掉 `mem=4608M`。该保留区完整位于同机原有 RAM bank 且无重叠。设备树回读只增加这个节点，GPIO 保留范围仍为 `1c 4`。设备侧回退从 120 秒延至 420 秒，首阶段备用回退为 450 秒。主机只观察状态，给现场留出设置向导的操作时间。

## 真机

- 内核早期报告 7,595,280 KiB 可用，Android `MemTotal=7,646,540 kB`（约 7.29 GiB）。`/proc/iomem` 确认 80 MiB 已保留。长时间内存压力待验。
- 第一阶段识别 QCA6390。Android 有 `phy0` 和 `wlan0`，完成向导期间获得 IPv4 和默认路由。网关 ping 收到 2/2 回复。已证实同一轮 Wi‑Fi 关联及局域网连通。
- Android 列出 60 和 120 Hz，选中的显示模式 ID 1 对应 120 Hz。样本中的应用渲染速率约 60 fps。触控 firmware 就绪，设置向导期间触控 IRQ 由 0 增至至少 3,994。实体键沿用 247/254 的验证，本轮未实按。120 Hz 的显示稳定性仍待独立验收。
- 初次启动反复卡在 `PersistentDataBlockService`。227.67 秒确认目标为 `loop54` 上的临时 PDB 文件，并现场修正 `/dev` 中两级目录的属组和遍历权限。处理后同一 boot ID `be53c636-fa50-4d5b-912a-e7ea939c51b3` 在 252.09 秒的 CDC 采样已显示 `sys.boot_completed=1`。314.02 秒两项设置完成标志均为 1，334.58 秒主窗口是 QuickstepLauncher。此临时权限修正需要在以后打包时固化到诊断载荷。
- 此轮 SELinux 为 Permissive，策略 SHA-256 为 `035a50591e615b4963d13d6a51cf4007ae6777bcba149ec769bdf1275e0c698ccbd`。原始 AVC、USB、CDC 和 ADB 样本均在本机镜像目录。正式 `boot_a` 冷启动、机内持久加密卷和 enforcing 尚待验收。

## 回退

420 秒时设备进入回退流程，00:38:56 确认同机 Fastboot。恢复原 TWRP 后核对两块启动分区的完整 SHA-256，`boot_a` 为 `123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`，`recovery_a` 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。最终设备停在原 TWRP，电量 62%。
