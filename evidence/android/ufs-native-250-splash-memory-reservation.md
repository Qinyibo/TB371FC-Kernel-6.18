# 250 · 保留原厂开机画面内存的双入口对照

2026-12-04 21:40–21:43，北京时间。<DEVICE-SERIAL>，spinel，解锁 A 槽，沿用 247 的 ACK 6.18.65 和机内 UFS 载荷。

## 离线校验和镜像

输入 DTB 的 /memory 原本已避开该区间。ABL 为 recovery 交付给 247 的实际运行时 DTB 改写了 /memory，使 0x9c000000..0x9e2fffff 落在 System RAM。250 给 /reserved-memory 增加一个同机实测的 35 MiB no-map 区间。编译后只增加这一个语义节点，与 DTB 头保留表和其他固定区无重叠。ARM64 Image、ramdisk、命令行、其余 boot v2 字段一致。普通启动包在 recovery 包之后补零至分区全长。

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| test-250-recovery.img | 26,849,280 | 3215747fec8911ccdc41e29af8d6bb0df7dedae1675b2b39dc01ce2f6bcaf1cb |
| test-250-normal.img | 100,663,296 | 4cc8c33b931a836d06c688d15640452f6b8d1fcb34c5b2b1e5ae939c1e14fc40 |
| board.dtb | 由上述两份镜像共同使用 | 26c9b4699a0fe97c54bd04626b607241f1d724ed76e2114e457df5ed593d0341 |

## 真机对照

- **recovery_a 通过。** 实际 /proc/iomem 报 9c000000–9e2fffff reserved。认证 ADB 在内核 uptime 50.49 秒读到 sys.boot_completed=1。仍使用机内 UFS system/vendor 与 RAM 数据卷。两档显示和三颗实体键的枚举保持可见。随后回 Fastboot，恢复原 TWRP 并验证整分区。
- **普通 boot_a 未通过。** 保留已验证的独立 TWRP。在重启应答后约 14.90 秒，USBHUB3 在原端口只登记同机 Fastboot。CDC 0 字节、没有认证 ADB，A 槽仍标为可启动，剩余重试 6 次。ETW 中 39.55 秒及以后出现的 ADB 属于主机发出的 TWRP 回读步骤。新增保留区单独应用未改变现象，ACK 是否进入及普通入口运行时 DTB 仍无正向证据。

两轮先后执行。最终原 TWRP 读回 boot_a SHA-256 为 123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626，recovery_a 为 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7。原始日志、镜像、回读和打包脚本留在 D:/capture/test-250-splash-memory-reservation/。普通入口 ETW SHA-256 为 94724c50e8ba28d589da86b2ca577876dab201a6f7940a5b37f4a08064fb1f34。

下一步用 249 实测的扫描地址、线性行格式及双 SSPP 覆盖范围做观测论证。必须先在可启动的 ACK 对照上验证观测通道，明确画面时序和可见性，然后才在普通路径使用。247 中的禁用 simple-framebuffer 只覆盖 672 行，不能用该尺寸代表全幅画面。
