# 248–249 · 同机普通启动的开机画面扫描证据

2026-12-04，<DEVICE-SERIAL>，A 槽。目的是在 USB 初始化前找到可归因于 ACK 内核的观测点。

- **248 只读。** 原 TWRP 通过标准 DRM ioctl 读到 CRTC 136 的有效模式为 2944×1840@120 Hz。两个 CRTC 共享 FB 269，其中 CRTC 190 的横向偏移为 1472。旧驱动仅返回 GETFB 元数据，行跨度 11,776 字节，32 bpp，色深 24。此 ABI 无物理扫描地址。DeepSeek 审计 f958a2082d30bae6a8fdbae8f1ae6974，探针实现 db69392ab6015990e128d2d7679bf117。收窄实现只读 CRTC 和 FB，因为 ACTIVE 属于 CRTC，connector 属性查询不适用。
- **249 普通 boot_a 阳性对照。** 216 的原厂派生 4.19.325 #53 原始 Image 哈希 95feb9b0e1640611ab60d1c8a194c081de8ad45a231a08f9c1ba08080a02f820，与使用的 WSL 编译产物一致。隔离重建给现有 SSPP 取址函数增加日志和只读字段采样。配置、模块符号 CRC 不变，构建系统同时重编了部分音频及 WLAN 对象。回读证实 ramdisk、DTB、命令行不变，原始构建树和输出仍匹配。镜像 100,663,296 字节，SHA-256 ac48df9b9051c370e14d1e4aa129f7345d30c13739d8b953e0146610ed25fa34。实机启动 24.828 秒读到专属 ADB 标记。

249 在现有 SDE 连续画面接管流程内约 1.744 秒捕获两条扫描源记录。

| SSPP | 扫描地址 | 宽×高 | 源 X,Y | 行跨度 | 原始格式 / 解包模式 / opmode |
| --- | --- | --- | --- | --- | --- |
| 1 | 0x9c000000 | 1472×1840 | 0,0 | 11776 | 0x000237ff / 0x03020001 / 0x80000000 |
| 2 | 0x9c000000 | 1472×1840 | 1472,0 | 11776 | 0x000237ff / 0x03020001 / 0x80000000 |

该源端格式的 fetch mode 字段为 0，bpp 字段对应 4 字节，符合 248 的线性行布局。锁定 4.19 SDE 以同地址将保留区一对一映射至 SMMU 后继续扫描。本轮证据覆盖原厂普通启动成功路径，仍要在实际 ACK 诊断入口校准早期画面标记。

原 TWRP /proc/iomem 将 0x9c000000..0x9e3fffff 划为保留区，原厂 DT 的 splash 35 MiB 与前 8 MiB display ramdump 重叠。247 的 ACK 运行时 /proc/iomem 将该窗口划在 System RAM，禁用的 simple-framebuffer 节点只声明了 672 行。这个设备树差异需要单独实测关联，现有记录无法归因 237 的 15 秒回 Fastboot。

249 仅写 boot_a，自动回同机 Fastboot 后用未动的 TWRP 读回候选，恢复后 boot_a 和 recovery_a 全区哈希再次匹配。原始材料在 D:/capture/test-248-stock-splash-observability/ 和 D:/capture/test-249-stock-early-scanout/。early-scanout.txt SHA-256 为 249c16561d47dec285811953adcc8220aef53fd9cff207099e5f27ad05c609fd。
