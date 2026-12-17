# 89 · Venus 0017/0018 三模块候选

## 构建来源与 ABI

2026-12-09 北京时间，在用户指定的新 SSH 入口上复用原构建机的 ACK 源码和输出。源码内核公共基线为 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`，协作分支为 `ab7d17e68c634b0897f3b212e81d7b7666fbad1b`。构建隔离目录在 `/hy-tmp/tb371fc-runtime-20261208.Aaof840T`，包含原厂外设所需的现有 TB371FC 移植源码和调整。实际设备配置为 `1fa269625aa626657f40572a24f8c120993609a615e3f5859ba939b7d06506ae`，工具链 Clang r596125，`ARCH=arm64 LLVM=1 LOCALVERSION=+`。以旧机现有的 [0012](../../patches/ack-61865/0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch) 为基础，在隔离源码树叠加 [0017](../../patches/ack-61865/0017-media-venus-decoder-session-csd.patch) 和 [0018](../../patches/ack-61865/0018-media-venus-streaming-lifecycle.patch)。

首次目标模块构建的 modpost 遗漏了同组 V4L2 依赖。改用隔离的 `M=` 模块目录和原内核符号表后，导入表仍显示若干现存符号的 CRC 为零。从备份中提取仍要保留的六个实机模块，按它们的 ELF `__crc_*` 导出数据补全隔离构建的 78 项导出，再运行 modpost。原始符号表和现有内核文件没有被改写。三个改动的模块一起构建。检查了所有新模块的 vermagic、导入 CRC，以及保留 ramdisk 模块是否仍要求这三个新模块的旧 CRC。[离线 ABI 校验](../../scripts/los23/host/check-venus-module-abi.py) · [历史 ABI 故障](81-2026-12-08-VENUS-TRACE-MODULE-ABI-BLOCK.md)

在隔离构建目录下，以 `modules_prepare` 生成一致的头文件，再分别调用 `make O=<隔离 out> M=<独立模块目录> ARCH=arm64 LLVM=1 LOCALVERSION=+ modules`。本地从实机备份提取 kernel、ramdisk 和 DTB，用[现有 newc 替换器](../../scripts/los23/host/replace-newc-ramdisk-files.py)替换三个模块，然后用现有的 AOSP mkbootimg 参数重组。拆包对比确认只有这三个 ramdisk 条目的内容改变，kernel 和 DTB 逐字节一致。

| 产物 | SHA-256 |
| --- | --- |
| 原 `boot_a` 整分区回读 | `a6608c69be746796b409a916253f4fee085d5b7bd0d9984253ed67db6baa0ae1` |
| 候选 `boot_a-0018.img` | `98d2a81b6b0884c33437da73d51c7ab1d867c93f2bc910e46157a9263e8a2b60` |
| `venus-core.ko` | `93492c4674afb021e426541c66062a385e8c0878e1aca397a3239ab4638d8aff` |
| `venus-dec.ko` | `c63f2d0103b61cd977eb8e91ce02f429ac71a56b5f8c13a7276a435becac6346` |
| `videobuf2-dma-contig.ko` | `7220ddd7bd7297a41189fc7c9ff309199df771f8fbe7bbb59e6ee53079f9f742` |

外设模块另行编译。Goodix、GT9772、CTN730 和 SMB1396 均通过离线 ABI 核对，本次媒体候选保留设备现有的外设版本。boot 和模块二进制留存工作区 `artifacts/2026-12-08/runtime-0018/`。

## 实机验证

`device-01`，TB371FC，Fastboot `spinel / a / unlocked: yes`，写入前 A 槽剩余尝试次数 6。仅执行 `fastboot flash boot_a` 和 `fastboot reboot`。Fastboot 客户端自动尝试读取 super 的前 1 MiB，bootloader 返回 `unknown command`，随后 `boot_a` 发送、写入和重启均返回 `OKAY`。Android 报告 `sys.boot_completed=1`。设备侧回读 `boot_a` 的候选长度 79,478,784 字节，与候选 SHA-256 一致。三个媒体模块及原相机模块均已加载，Codec2 V4L2 服务为 `running`，Venus decoder 节点存在。DTBO、super、userdata、metadata、recovery_a 未写入。

| 同一探针 | 重启前的旧镜像 | 0018 候选 |
| --- | --- | --- |
| 1080p AVC | 本轮在 MediaCodec.start 失败。历史有 240/240 + EOS | 240/240 + EOS，8.14 秒 |
| 360p HEVC | 本轮在 MediaCodec.start 失败。历史有 300/300 + EOS | 300/300 + EOS，6.71 秒 |
| 4K HEVC | 本轮在 MediaCodec.start 失败。历史有成功与停滞 | 22 秒限时轮未完成。另一轮收到 EOS，只有 239/240 帧。 |

候选三个工作负载新增 `VB2_DMA` 和 `VENUS_DMA` 记录均为 0。旧镜像此前完成 1080p AVC 的一轮曾新增 696 条记录。重启改变了设备状态，本轮没有将两组证据换算为解码加速或稳定性提升倍数。Surface 探针统计输出缓冲，仍需实际屏幕回放验收。

4K 少帧轮记录了 2,972 条 VB2/V4L2 事件。240 个有效 OUTPUT 缓冲全部完成；239 个非空 CAPTURE 缓冲完成并被取回。Codec2 内部输入标识 177（样片第 178 个输入，原始 PTS 6 秒）有成功 OUTPUT 完成，没有对应的有效 CAPTURE 完成。少帧点已缩小到输出交给 Codec2 之前。

## 独立 PPS 空闲对照

候选已启动后，在 TCPM `online=1`、USB 类型 `C`、电荷泵 `online=0` 时，用 ADB 单独热加载已核对 SHA-256 的 SMB1396 模块 `c3fe3ad7451db5f7535d86ec78d064e986862fe8782e566ac77890a1af56b0ff`。使用与[报告 86](86-2026-12-08-PERIPHERAL-RUNTIME-HARDENING.md)相同的 i2c/smbus 地址过滤。10.03 秒窗口读事件从旧驱动的 50 条降到 0；TCPM 状态和关闭的电荷泵状态保持一致。此范围为 `DEVICE_VERIFIED`。当前新 PPS 模块仅在本次启动生效。实际 PPS 充电、VBUS 异常退出和持久化仍待复验。

整体候选仍为 `PARTIAL`。设备原始 boot 回读、候选镜像、短时间跟踪与模块留在本地，提交只含脱敏证据与复现方法。
