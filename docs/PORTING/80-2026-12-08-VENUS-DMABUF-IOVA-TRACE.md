# 80 · Venus SMMU 故障地址与 DMA-BUF 映射关联

## 当前状态

`PARTIAL / BUILD_ONLY`。设备仍以 A 槽运行 ACK 6.18.65 `#15`，系统启动完成。设备导出的 `/proc/config.gz` 解压后与归档的 `kernel-15.config` 完全一致，SHA-256 均为 `1fa269625aa626657f40572a24f8c120993609a615e3f5859ba939b7d06506ae`。本轮没有启动解码任务，也没有写入分区。

从 Android 官方 `kernel/common` 固定提交 `c22205f6c5bc5c483d45ffd8d39340a505976a2a` 恢复了内核源码。报告 60 的同一源码基线得到确认。归档补丁 `0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch` 可在此基线上干净应用，但当前运行设备是否包含该补丁仍未知。

## DMA 映射路径

在该内核基线上，VB2 contig allocator 对每个 DMA-BUF 执行 attach 和 `dma_buf_map_attachment_unlocked()`。它检查首段连续长度不少于请求长度，再将 `sg_dma_address(sgt->sgl)` 保存为 `venus_buffer.dma_addr`。Venus 将该地址、分配长度、填充长度和 offset 放入 HFI 输入或输出包。因此仅记录 Codec2 输入 fd 无法证明故障地址归属。

归档诊断补丁 [venus-dmabuf-iova-trace.patch](../../patches/diagnostic/venus-dmabuf-iova-trace.patch) 在 allocator attach/map/unmap 处记录队列、VB2 index、DMA-BUF inode、映射 IOVA、连续长度、请求长度、SG 段数和 DMA 方向；在 HFI 首次提交处记录队列、index、buffer kind、地址、长度及 offset。若 `0xfe800000` 与任一映射匹配，即可识别对应队列与缓冲；若 unmap 先于故障，也会在日志中体现。

## elish 同 SoC 参考核对

用户提供的 `Lw5959/xiaomi-elish-linux-6.18` 以 Linux 6.18.32 主线 `qcom-venus` 作为 Venus 驱动，README 声明解码节点 `/dev/video14`、编码节点 `/dev/video15`，并报告 HEVC 使用记录。公开补丁目录中的 `0005-media-elish-camera-pm8008-ov13b10-ov8856.patch` 是相机传感器适配，不是 Venus 解码补丁；仓库未提供可直接移植的 Venus 驱动修复。

TB371FC 的 #15 配置已启用 `CONFIG_VIDEO_DEV=m`、`CONFIG_VIDEO_QCOM_VENUS=m`、`CONFIG_DMA_SHARED_BUFFER=y`、`CONFIG_DMABUF_HEAPS=y` 和 `CONFIG_ARM_SMMU=y`。本项目的打包脚本已将 Venus 模块、固件和 V4L2 Codec2 服务作为集成路径。因此可复用的参考结论是沿用主线 Venus 驱动并正确提供固件和 Android V4L2 用户态；elish 的公开资料没有给出足以解释本机 `0xfe800000` 故障的专属修复。当前应继续追踪该地址的真实映射与 HFI 提交生命周期，再按实测结果修改驱动或缓冲管理。

## 构建检查

- 源码基线：ACK 6.18.65 使用的 `kernel/common` 提交 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`。
- 活动设备配置：与归档配置逐字节相同。
- 设备配置指定 `CONFIG_EXTRA_FIRMWARE_DIR=/hy-tmp/ack-61865-planA/fw-embedded`。内核源码、工具链与诊断构建结果保存在云端构建仓库 `/root/ack618-venus-diag/`。
- 云端已用 Android Clang r596125 构建 `vmlinux` 与模块并生成 `Module.symvers`。记录的 `vmlinux` SHA-256 为 `76d2d378a7c8a5742ae180b6d23b148b64f0a5d93b14c745bc883fb4e5bc5a84`。诊断相关模块已生成，哈希见下方。该构建没有生成 `Image.gz`，也没有完成候选启动镜像打包。
- 构建期间 `olddefconfig` 删除了源码树中没有定义的 `CONFIG_TOUCHSCREEN_NT36523_SPI`、`CONFIG_BACKLIGHT_TB371FC_KTZ8866`、`CONFIG_TYPEC_MUX_PS5169`。这会改变活动配置与候选配置的完整性状态，必须先确认相关驱动是否由其他配置或源码提供，并检查模块 ABI、vermagic 和依赖，才能形成可刷候选。
- 先前关于“云端只剩 Soong 工作树、没有 `Module.symvers` 且未生成模块”的描述已过时。构建步骤和输出已保存在云端构建仓库。本报告据此修正状态为 `BUILD_ONLY`，不将构建完成记为设备验证。
- 既有板级补丁集包含不同于公开基线的上下文差异。例如 `0003` 与 `0004` 的原始补丁无法按原样应用。诊断候选不应把整个历史补丁系列盲目叠加到公共基线上。

云端生成的诊断模块哈希如下：

| 模块 | SHA-256 |
| --- | --- |
| `venus-core.ko` | `194af1339338f7054542e3f2672d7cf1a22c747df233b5360f853a5d6251f7d6` |
| `venus-dec.ko` | `1e9c796763196db87069d81d5c57d53e72b4d7b7e94aeffe3456655f384e7966` |
| `videobuf2-common.ko` | `6d1349528bad59667b76fdd07513a54c20275d95da8670e59e417e72acb3b815` |
| `videobuf2-v4l2.ko` | `a83020aac04c7f166418873267965fe5aea7f6275d8cbae54a3ac5ade1820fee` |
| `videobuf2-memops.ko` | `8e27ddb38405709791c7e832f10b09ef6fd6ccc5197fc888d81feebba4f78cac` |
| `videobuf2-dma-contig.ko` | `b86dd8a49fd25ecddc5a4630a0190f658b2f6a1033f73f4dba5ee931a17a4c1b` |
| `videodev.ko` | `9aa0c78fc80f7a606ba38151ec6d66441abd4fa910776f86dcfebcdefeb4e41c` |
| `v4l2-mem2mem.ko` | `c4f3ff694ed6d877a53403ea84689ee25499f11a8add39e828fd93affdb32890` |

## 下一步

沿云端已完成的构建继续，核实配置差异、所有诊断模块 vermagic/依赖与 `Module.symvers`，并生成 `Image.gz` 和可审阅的候选 `boot_a.img`。确认候选保留 #15 的启动配置后，再采集一次最小 AVC 样片的 attach/map/HFI/unmap 与 SMMU 故障时间线。根据映射归属实施针对性修复并复验。设备刷写前确认系统已正常启动、槽位为 A，且仅更新获准的 `boot_a`。
