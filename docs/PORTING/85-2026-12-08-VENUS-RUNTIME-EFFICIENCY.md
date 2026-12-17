# 85 · TB371FC 内核运行时审计与 Venus 缓冲减负

## 实机基线

2026-12-08 23:13–23:21（北京时间），`device-01`、`ro.boot.hardware=tb371fc`、A 槽、ACK 6.18.65 #15，原生 UFS，`sys.boot_completed=1`。仍使用[报告 82](82-2026-12-08-VENUS-DMAHEAP-PERSISTENCE.md)归档的 boot 回读（`a6608c69be746796b409a916253f4fee085d5b7bd0d9984253ed67db6baa0ae1`）与 super（`99f1f99f23e138a07b887ca3a99bdb06ab51b60a5e6ce2e49bcba489177625b8`）。本轮没有刷写或重启。有效内核[配置](../../evidence/2026-12-07-goodix/kernel-15.config)与公共源码基线继续沿用[交接](../../HANDOFF-2026-12-08-VENUS-DMAHEAP.md)。内核公共基线 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`，原已部署候选工具链为 Clang r596125。

| 检查 | 实测与判断 |
| --- | --- |
| 内存与调度 | USB 连接时，`MemTotal=7701464 kB`，`MemAvailable=4681608 kB`，CPU、内存和 I/O 的 60 秒 PSI 均为 0.00，`/proc/swaps` 无活动项。这一窗口没有看到打开 swap 或更改 reclaim 参数的依据。 |
| CPU idle 与整机休眠 | 基线启用了 `menu`，CPU0/4/7 的深一档 CPU idle 累计驻留均超过 5,000 秒。SystemSuspend 尝试计数和内核成功/失败计数仍为 0。USB Gadget 为 `configured/high-speed`，`a600000.usb` 唤醒源连续持有约 5,740 秒，符合有线 ADB 息屏保护。[报告 62](62-2026-12-06-USB-SCREEN-OFF-DISCONNECT-FIX.md) · [拔线历史对照](75-2026-12-07-S2IDLE-ENTRY-AUDIT.md) |
| 驱动热点 | 当前实机日志中的 VB2 记录为 attach、map、unmap。额外 IOMMU 查询与 exporter 信息属于归档的扩大追踪版。在 USB 连接条件下，本轮可直接归因的运行开销在 Venus/VB2 数据路径。 |

## 1080p AVC 稳定性及调试开销

同一 240 帧样片 `avc-1080p.h264`（SHA-256 `526d16c8116efb68481afa4f3723827bea4cca3fe59d2cadce32b4685b830ab9`）、设备既有 Surface 探针（JAR SHA-256 `984c1acc8c4883ab069eb8469cda6f28c9532a63ef0d1dc59e542afc5965fbe0`）。首轮未加 ioctl 跟踪。第二轮对现有 Codec2 HAL 进程临时附加 `strace -f -e trace=ioctl`，退出后解绑，临时设备日志已删除。

```text
first run:
  Default decoder for video/avc: c2.v4l2.avc.decoder
  (OUTPUT_MPLANE)Requesting 16 buffers.
  Queue 10: got 16 buffers.
  (OUTPUT_MPLANE)VIDIOC_STREAMON failed
  Failed to streamon input queue.
  MediaCodec.CodecException at MediaCodec.start

second run:
  VIDIOC_REQBUFS OUTPUT_MPLANE count=16 => 16
  VIDIOC_STREAMON OUTPUT_MPLANE = 0
  PASS component=c2.v4l2.avc.decoder decoded_frames=240 eos=true
  10.17 s real (with ioctl tracing)
  fresh_traces attach 232
  fresh_traces map 232
  fresh_traces unmap 232
```

第二轮的 696 条 DMA 诊断记录按试验前的设备 uptime 截断计数。完成轮的耗时受 ptrace 影响，仅作取证。首轮未收到驱动 errno，失败发生在 OUTPUT STREAMON 阶段，本补丁涉及 CSD 入队，二者的因果关系尚无证据。此前 4K 停滞也保留待查状态。

## 内核源码变更

[0017](../../patches/ack-61865/0017-media-venus-decoder-session-csd.patch) 将待合并的 AVC/HEVC 头移至解码器私有会话，复用队列已有的实例锁，移除全局互斥锁、全局查表和 CSD 表的 16 槽限制。每个待处理头最多占用 8 KiB。首帧处理完后释放缓冲，OUTPUT 停流在 HFI 错误分支也会清理，关闭会话再次兜底。无待处理头且输入过大时无需 DMA-BUF CPU 同步、映射和 Annex B 扫描。合并前先检查平面边界。内核 vdec 源码净减 40 行，公共 `struct venus_inst` 布局没有变化。

运行候选保留既有 [0012](../../patches/ack-61865/0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch) 的解码逻辑，在其上应用 0017。VB2 与 Venus helper 保留普通源码，诊断时再使用[原有追踪补丁](../../patches/diagnostic/venus-2026-12-08-media-source.patch)。已从 Android 公共源码恢复文件并分别应用两种补丁组合，确认二者的 `vdec.c` 逐字节一致，普通候选源码没有这些 DMA 调试调用。移植树的其他模块和设备树保持既有组合。

[宿主 sanitizer 测试](../../scripts/los23/host/test-venus-decoder-csd.py)从补丁应用后的真实 `vdec.c` 抽取 CSD 处理函数，使用桩函数覆盖 20 个会话、AVC/HEVC 分离头、DMA-BUF 与 MMAP、边界与过大包、映射失败、分配失败和资源回收。AddressSanitizer 与 UndefinedBehaviorSanitizer 均通过。[Android 公共源码](https://github.com/aosp-mirror/kernel_common/tree/c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/media/platform/qcom/venus)

## 当前验证边界

既有实机候选为 `PARTIAL`。0017 已通过补丁应用和宿主 sanitizer 测试。项目现有云机 SSH 连续两次在认证前关闭连接，本轮没有取得匹配实机 ABI 的编译产物。因此没有刷入 0017，也没有将源码减少的开销换算成实机加速。后续实机对照使用同一探针和样片，分别记录无跟踪的输出帧数、EOS、解码耗时和 CPU 时间，核对是否消除 DMA 调试噪声，再查 OUTPUT STREAMON 的具体失败返回及 4K CAPTURE 停滞。拔线待机另按报告 75 验证。
