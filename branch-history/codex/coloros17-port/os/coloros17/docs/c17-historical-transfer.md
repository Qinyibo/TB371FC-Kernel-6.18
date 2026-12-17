# C17 历史交接成果迁移记录

本机存在一套 2026-11-18 的 C17 实机交接成果，来源目录为
`/Users/xiuyityer/Documents/Codex/TB371FC-ColorOS14-Port/c17-handoff/`。
该成果运行在 4.19.325-perf+ 和旧的 #789 内核上，不能直接替换当前 ACK 6.18.65 底座。

## 可迁移的用户空间成果

- C17 VINTF 30.0 映射和 VNDK 30 声明的处理方法。
- EROFS first-stage 挂载和 vendor_boot fstab 的审计方法。
- 原生笔刷新率桥接、四扬声器旋转翻译和 C17 用户空间启动配置。
- ZUI 相机作为原生 ColorOS 相机不可用时的用户空间替代方案。
- 投屏、通信共享、QSPM、Wi-Fi 和工程服务的故障记录与回归边界。
- GPU PreCacheService 空指针崩溃的实机证据和待修复调用路径。

这些成果需要重新挂接到当前 `os/coloros17/` 的 framework、overlays、vintf、init 和 tests 目录，并逐项对齐 TB371FC 6.18 HAL。

## 不能直接迁移的内容

- `kernel/final-kernel.patch` 中面向 4.19 的 BPF ringbuf、rmnet、QCA Wi-Fi 和 arm64 LSE 改动。
- 旧 C17 `fstab.qcom-c17`、4.19 vendor_boot 和旧动态分区布局。
- 旧 SM8750/供体设备的 vendor 二进制、DTB、固件和服务模块。
- 以 SELinux Permissive 作为前提的临时启动方案。

当前本机 ACK 6.18.65 源码快照已经包含 `BPF_MAP_TYPE_RINGBUF`、`bpf_ringbuf_reserve`、`bpf_ringbuf_output`、dynptr 和 verifier 支持。旧 C17 ringbuf 补丁因此不能直接套用。是否仍需行为修正必须以 6.18 源码和实际 ColorOS netd 失败证据重新判断，禁止按补丁文件名直接套用。

## 当前迁移顺序

1. 将历史 C17 的 framework/VINTF 变更拆成独立输入，并与当前 Android 17 system manifest 对照。
2. 把原生笔、旋转、投屏和通信共享功能拆成 ColorOS 专属 overlay 或服务适配。
3. 用 TB371FC 已验证的 6.18 vendor/init/fstab 生成器替代旧 C17 4.19 vendor。
4. 先完成离线镜像审计，再进行用户授权的单分区实机测试。

历史交接报告仍是证据来源，不代表当前 6.18 ColorOS 候选已经通过实机验证。
