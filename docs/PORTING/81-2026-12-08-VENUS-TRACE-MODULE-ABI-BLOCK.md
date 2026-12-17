# 81 · Venus DMA 追踪候选的模块 ABI 阻塞

## 状态

`BLOCKED`。追踪补丁已构建，但诊断模块与设备运行中的 ACK 6.18.65 `#15` 模块 ABI 不匹配。刷入仅替换 9 个媒体模块的候选后，Android 正常启动，但 `venus-core.ko` 和 `venus-dec.ko` 无法加载，解码节点没有注册，因此本轮没有运行 AVC 解码，也没有得到 DMA 映射追踪数据。

设备已恢复原始 `boot_a` 并正常运行。当前 A 槽 `sys.boot_completed=1`，内核为 `6.18.65-tb371fc-android16-firststage+ #15`，`boot_a` SHA-256 为 `70e7870a508145f0ee7eb969090d38baca0f97cbf91ddca2ce84b0fab3f57eed`。没有修改其他分区，也没有格式化 data。

## 候选归因

- 公共源码基线：`c22205f6c5bc5c483d45ffd8d39340a505976a2a`。
- 工具链：Android Clang r596125，云端 `/root/ack618-venus-diag/`。
- 诊断内核 `Image.gz` SHA-256：`1713a385be167997c46c215ef1f8eb9778da3e285fa7b8cce908a640beea88a1`。
- 完整替换 kernel 与 9 个模块的候选 SHA-256：`2183807ea34aa0d19b975147d9e3d0c5d385810d436f0d6a8fedc7bfb7d9b010`。该候选上一轮启动后回到 fastboot，随后已弃用。
- 为隔离启动失败原因，另构建保持 #15 kernel 和 DTB 不变、只换 9 个媒体模块的候选，SHA-256：`c893acc044618add974752b29e082e51bd3389f5c96bee8c94d403aab0d87464`。
- 原始 #15 boot 镜像与模块隔离候选分别归档在 `artifacts/2026-12-08/venus-module-only-candidate/`，不进入 Git。

## 实机结果与根因

模块隔离候选能进入 Android，证明先前完整候选回退 fastboot 与 Android 模块加载链不是同一个现象。设备启动日志显示诊断 `venus-core.ko` 未解析 `v4l2_m2m_init` 等符号，`venus-dec.ko` 同时出现大量未解析符号及 `v4l2_fh_init`、`v4l2_event_subscribe`、`video_ioctl2` 等符号 CRC 不符。启动脚本因此无法加载解码器。Codec2 测试随后报告 `No devices supporting H264`，没有产生 `VB2_DMA` 或 `VENUS_DMA` 追踪行。

本地从运行设备读取的 `/proc/config.gz` 解压 SHA-256 为 `1fa269625aa626657f40572a24f8c120993609a615e3f5859ba939b7d06506ae`，与报告 80 使用的配置哈希一致。云端从该配置执行 `olddefconfig` 时有三个源码树未定义的厂商配置被丢弃。更关键的是，诊断树仅以公共源码提交构建，未应用 #15 的 ACK 补丁栈。之前仅将新构建模块之间的符号 CRC 与原 ramdisk 对比，不能证明它们与运行内核 ABI 兼容。当前的启动日志已直接证实不兼容。

本轮最初使用的测试 runner 也引用了 `avc-1080p.h264`，尽管配置为 176×144；在错误文件路径处退出，没有触发解码。随后修正 staging 和输入名称，恢复到原始 #15 镜像后再次启动的探针，因 Venus decoder 模块未加载而在 `MediaCodec.start()` 失败。有效 AOSP 176×144 样片 SHA-256 为 `347ea6729811284e4768e9c8a5677be4f5b21f6b39b110430ecffa4ce94d9ece`，元数据 SHA-256 为 `058b4ccdd3322b982b0e3abe5a8689771e072dd5e8fd82d4df937d8b35a4b0cc`。

## 下一步

以 #15 已验收源码与补丁栈为基线重建输出。获取与活动镜像完全对应的 `Module.symvers` 或重建完整基线，使用设备实际 `/proc/config.gz` 并保留其额外厂商配置。重新生成并核对所有受影响媒体模块的 `__versions`，确认 Venus 模块能加载并创建解码节点后，再用本报告记录的 176×144 样片采集映射和 HFI 提交时间线。

此轮测试未达到追踪验证级别，故障归类为 `BLOCKED`。Elish 仓库没有提供可直接复用的 Venus 解码补丁，报告 80 的参考结论仍适用。
