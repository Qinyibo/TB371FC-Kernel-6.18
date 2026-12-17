# test-087 · 审计日志对照

在 083 的同一 Image、DTB、initramfs 和 TF 镜像清单上，只追加 `audit=0`。80,601,088 字节 boot v2 recovery 的 SHA-256 为 `b6fd843349673953cef5c8f6becc45aa95c3fe5d78039f51ada5c489d606f7d5`，位于执行端 `outputs/tb371fc-linux618-android16/local-test-087-sd-audit-off/`。核对同机和回退包后只刷 `recovery_a`，TF 卡留在平板内。

- Linux 192.20 秒交接 Android，211.32 秒通过认证 ADB 确认八核在线。随后自动应用 085 的两项 RAM 路径权限修复及停用启动动画。`audit: initializing netlink subsys (disabled)` 读回成功。捕获到的内核日志含 4 条 `avc: denied`，同类 085 日志为 212,305 条。采集时长不同，数量仅用于确认日志量显著变化。
- `system_server` PID 2451 通过 Phase 500、550 和 600。249.18 秒 ADB 仍能查询，`persistent_data_block` 已注册，`sys.boot_completed` 为空。最后捕获的 watchdog 心跳为 236.367 秒。239.493 秒 `time_daemon` 第四次退出，随后 init 启动 `flags_health_check UPDATABLE_CRASHING`。Android 日志末段在初始化用户 0 的 SyntheticPassword。现有日志不足以认定任一事件触发复位。
- 北京时间 03:43:16.057 诊断 USB 消失，距 `0106` 出现约 72.625 秒，03:43:33.869 重新枚举 R108。降低审计日志没有消除故障。桌面待验证。

[镜像校验和真机摘录](../../evidence/los23/local-test-087-sd-audit-off/)

## 并行核对 ACK 6.18.65

原缓存归档在约 65.8 MB 处截断。从 [AOSP kernel/common 镜像的锁定提交](https://github.com/aosp-mirror/kernel_common/tree/c22205f6c5bc5c483d45ffd8d39340a505976a2a) 重新取得 263,415,884 字节完整归档，通过 `gzip -t`，并在独立 WSL 源码目录执行 `olddefconfig`。使用 082 同版内核的实际配置作输入。C Binder、DMA-BUF system heap、FunctionFS、pstore 和 watchdog 选项保持，`.64` 自定义 `MEMFD_ASHMEM_SHIM` 被去掉。该 ACK 的官方 `ASHMEM` 依赖 `SHMEM && RUST`，现有 WSL PATH 未提供 clang、rustc 和 bindgen。此轮只完成实际配置迁移核对，有效 ACK Image 和同编模块仍待构建。[配置差异和 SHA-256](../../evidence/ack/2026-12-01-c22205f-082-olddefconfig/)
