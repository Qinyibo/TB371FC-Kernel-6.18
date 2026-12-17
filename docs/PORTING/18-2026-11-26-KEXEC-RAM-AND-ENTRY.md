# TB371FC kexec 内存描述与入口定位 · 2026-11-26

## 修复 v3 的空内存节点

已核对发布版 R108 watchdog-off v3 的完整 SHA256 `659b595567112f24baf96a7a380925df73c1fe489ae3890bba63b7eda3aceff2`。独立解包确认 R108 实际传给 kexec 的第二阶段 DTB 与仓库诊断 DTB 一致，唯一的 `/memory@80000000/reg` 为 `<0 0x80000000 0 0>`。ARM64 的 kexec-tools 2.0.28 使用显式 `--dtb` 时会设置 bootargs 和 initrd，正常跳转路径没有从第一阶段导入 memory bank。[kexec-tools ARM64 源码](https://raw.githubusercontent.com/horms/kexec-tools/v2.0.28/kexec/arch/arm64/kexec-arm64.c) · [Linux ARM64 启动约定](https://docs.kernel.org/arch/arm64/booting.html)

在本次 TB371FC 的 TWRP #789 中实时取得 FDT 和 root 可见的 `/proc/iomem`。核对顶层 System RAM 归属于运行时 FDT 的内存 bank，并从新映射中跳过已有的 `reserved` 子区间。生成的 6.18 DTB 含约 6.66 GiB 可用范围，原有保留节点与 FDT reservation map 均保持。装载窗口限制为 `[0xa4000000,0xae200000)`，当前真机 RAM 图、11 月 25 日存档和第二阶段 DTB 保留节点均允许这段范围。离线核对 6.18 Image 的 `text_offset=0`、`image_size=0x4580000`，窗口可容纳 Image、DTB、initramfs 和对齐余量。实际段放置仍由 R108 加载器决定。

v4 使用同一份 R108 内核、同一份 Linux 6.18 Image 和 initramfs，仅替换第二阶段 DTB、对应校验和，并给装载器加入窗口参数。载体 SHA256 `53b3a470dbdd7ee0d5db260cbfb6d8d203de04d1b8efbdb04d681ad2a2ce0f5d`。2026-11-26 真机核对 `spinel`、历史同一测试序列号和 A 槽后写入 `recovery_a`。Mac 取得 R108 第一阶段 CDC ACM，日志确认 `kexec_loaded=1`、应用侧看门狗未启动以及跳转已预备。主机第 31 秒观察到断开，观察至第 120 秒仍无 6.18 CDC。操作者看到设备停在 Lenovo 标志，随后手动进入 Fastboot。v4 修复了设备树的启动前提，但尚未取得 6.18 运行证据。

## 第二阶段入口探针

保持 v4 的 R108 内核、第二阶段 DTB 和装载窗口，改用 96 字节 ARM64 入口。入口的唯一外部动作是使用本机运行时 FDT 已确认的 PSCI SMC 传输调用 `SYSTEM_RESET`。R108 只有收到主机通过 CDC 发出的一次触发后才跳转。正确复位后即使再次进入 recovery，也会等待新的触发。入口探针的结果独立于 6.18 内核是否启动。

探针载体 SHA256 `04f3ebf68d5e4eb3304b3a87b80f03796e915974a788e172fda50867ad360e3a`。原始主机串口、USB 时间线及镜像保存在 `artifacts/2026-11-26/kexec-next/`。

首次探针在真机装载成功，主机第 26.7 秒发出唯一触发，R108 串口确认接收并预备跳转。观察至第 120 秒，主机没有看到首次串口断开，也没有确认新的 R108 启动。这个结果无法判定 ARM64 入口执行与否，尤其无法确定停点是在手动 UDC 解绑、kexec 关机还是架构交接。

另已生成单变量对照 `tb371fc-r108-kexec-entry-kernel-usb.img`，SHA256 `0050db990ea785bc4f8fc67b1fa0df81c5112f633f2e213415c75631796fe422`。独立解包确认仅改动 stage-1 脚本，由正常 kexec 关机处理 USB，第二阶段仍为同一探针。该对照随后写入同一设备和槽位。R108 第二次接收触发后，主机时间第 73.0 秒断开 CDC，第 83.7 秒再次打开 R108 CDC。新一轮 R108 的绑定时间为内核 1.470 秒，前一轮为 1.441 秒，且未报告 kexec 返回。这与入口探针触发复位一致；由于最后一条交接日志早于执行点，仍不能单独排除关机路径触发复位。

完整的后续对照保留 v4 的 6.18 Image、补好 RAM 的 DTB 和 initramfs，沿用主机一次触发及由 kexec 完成 USB 关机的条件。候选 `tb371fc-r108-kexec-v4-kernel-usb.img`，SHA256 `107ef7b1439d58dbbc7c17eec00c108d509421e6018ebb514d7af8030d5d3ff7`。

完整 6.18 对照已写入 `recovery_a` 并保留。R108 第一阶段报告装载完成，主机第 26.9 秒触发跳转，R108 确认接收。观察至第 150 秒，USB 主机仍只见原第一阶段枚举，没有收到新的 6.18 CDC 日志。这一观察不能证明第一阶段仍在执行，也不能定位真实 Linux Image 的停点。探针载荷与真实 6.18 载荷不同，探针看见的复位不能归属于真实内核。

对实际 6.18 Image 提取内建配置，确认当前仍为 `VA_BITS=52`，开启 KASLR 与 EFI。DTB 的 `stdout-path` 指向已启用的 `qcom,geni-debug-uart`，寄存器起点 `0x988000`，但当前主机只采 USB CDC，未连接该硬件 UART。下一轮应给真实 Image 加早期入口或 UART 观测，再比较 48 位 VA 配置，避免用同一无日志载荷重复试跑。
