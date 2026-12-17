# UFS、内存和启动链路

- 硬件：SM8250 原生 UFS、8 GiB LPDDR，设备使用 A 槽普通 `boot_a`、`dtbo_a`、物理 UFS `super`、`userdata`、`metadata`。
- 来源：`patches/platform/0003-arm64-dts-qcom-record-tb371fc-ufs-topology.patch`、`configs/tb371fc-ack61865-planA-full.config`、`docs/PORTING/52-2026-12-05-UFS-NATIVE-BOOT-FULL-HARDWARE.md`。
- 有效修复：`tb371fc_hi_bad_window@1d3000000` 使用 `no-map` 绕过坏区，历史实机约 6.49 GiB 可用内存。
- 依赖：ACK 6.18.65、UFS DTS、原生 `super` 和匹配的 ramdisk。启动链路不使用 `recovery_a`、kexec 或 NBD。
- 复现：准备固定源码，应用 `board` 补丁，使用 `scripts/los23/host/make_super_and_vbmeta.py` 生成稀疏 `super`，核对 A 槽和 `product: spinel` 后刷写已授权分区。
- 实机：记录 fastboot 实际返回、bootloader 槽位、镜像 SHA-256、冷启动 ADB 和完整 dmesg。`fastboot boot` 已知返回 `unknown command`。
- 跨 ROM：保持 boot header、dtbo、UFS fstab 和模块 ABI 一致，ROM 层只能覆盖自己的 init/fstab。
- 状态：历史镜像 `DEVICE_VERIFIED`。12 月 12 日 d216aa2d 黑屏循环重启。后续 afe7fb4c 已启动到 LOS 23，回读哈希匹配。
