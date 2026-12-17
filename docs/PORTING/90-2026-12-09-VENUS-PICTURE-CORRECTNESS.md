# 90 · Venus 硬解逐帧画面对照

后续的压缩输入同步 A/B、会话释放修复与活动镜像见[最新交接](../../HANDOFF-2026-12-09-VENUS-PICTURE.md)。

## 当前实机基线

2026-12-09 北京时间，使用匿名设备 `device-01` 的 TB371FC A 槽，ACK 6.18.65 #15，机内 UFS LineageOS 23 / Android 16。源码公共基线为 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`，协作分支测试基线为 `22a58e2c56ea277217879d0b678a580dccd677e4`。本轮临时覆盖 Codec2 动态库及热换 Venus 解码模块，试验后恢复原库、原模块和媒体服务。设备继续运行 Android。

| 实机文件或分区 | SHA-256 |
| --- | --- |
| `boot_a` 镜像前 79,478,784 字节 | `98d2a81b6b0884c33437da73d51c7ab1d867c93f2bc910e46157a9263e8a2b60` |
| `dtbo_a` 全分区 | `b376a4e8f1a8f81e99baa8bec74615e0b2bf1b7bfdecbcb360dcc763dc596056` |
| `vendor_a` 逻辑卷 | `5290a0550075d820437b08b15c64de9bb822d461e512de96814c0beae7508f1f` |
| `libv4l2_codec2_components.so` | `cc24b1ddddf02ce989b14f6925a2c5f8a1c3b66fcda35cf662c2a3dd818b90c9` |
| `libv4l2_codec2_common.so` | `2f9bc5d4d8996f75e79fcc0f8883d8a51ade499e14a0e4ae452767c1a6b71838` |
| Codec2 AIDL 服务 | `a07bfc77d9759d537f25bdc36adeb159b4de3beabce9d930bbb2a88ffded1f9a` |
| `mapper.minigbm.so` | `2345d707ddc3c6c00a40904be66875abbd563b4b54b7e865e4618bcfcdcc91ac` |

第一阶段 Venus 模块及内核配置哈希见[报告 89](89-2026-12-09-VENUS-RUNTIME0018-DEVICE.md)。

## 相机原片与合成样片

相册目录中两份原始录像均为 1920×1080、约 30 fps、H.264 Constrained Baseline Level 4.1、8 位 YUV420，长度分别为 166 和 164 帧。两片用 Android 软件解码 Surface、直连 V4L2（MMAP OUTPUT 与系统堆 DMA-BUF CAPTURE）分别抓取前 16 帧，全部与 FFmpeg 软件参考逐像素一致。原机 Codec2 硬解 Surface 两片都交付全部帧和 EOS，但第 5 至第 16 帧出现颜色或块状误差，最低平均 PSNR 分别为 26.30 和 23.29 dB。工作区原片、原始 YUV 和相机目录文件名只保存在本地。[脱敏原片结果](../../evidence/2026-12-09-venus-pixels/camera-compare.txt)

| 首轮合成样片 | 软件与直连 V4L2 的像素一致帧 | 硬解 Surface 的像素一致帧 | 硬解 Surface EOS |
| --- | --- | --- | --- |
| 1080p AVC 全 I / I+P | 各 8/8 | 6/8、4/8 | 两组各 36 帧并收到 EOS |
| 4K AVC 全 I / I+P | 各 8/8 | 8/8、4/8 | 两组各 36 帧并收到 EOS |
| 1080p HEVC 全 I / I+P | 各 8/8 | 6/8、4/8 | 两组各 36 帧并收到 EOS |
| 4K HEVC 全 I / I+P | 各 8/8 | 7/8、8/8 | 全 I 组 36 帧并收到 EOS，I+P 组未通过 |

首轮 8 组硬解 ByteBuffer 都未得到可比较像素。分别出现组件启动失败或异步取消。每组只比对抓到的前 8 帧，直连测试在样本窗口结束后主动停止。这个矩阵涵盖 8 位 AVC/HEVC，两种分辨率以及全 I 与 I/P 两类。补充的 libx264 I/P/B 样片在 1080p 抓取 12 帧，直连 V4L2 的 MMAP CAPTURE 与 DMA-BUF CAPTURE 分别 12/12 像素一致。相同码流在 Codec2 Surface 出现局部破碎、PTS 乱序及 35/36 后 EOS。全 I 帧和无 B 帧的相机原片也会出现画面损坏。[矩阵](../../evidence/2026-12-09-venus-pixels/matrix.csv) · [直连 CAPTURE 内存 A/B](../../evidence/2026-12-09-venus-pixels/direct-mmap-dmabuf.txt)

合成 AVC 在 PTS 233,333 微秒的图像从左到右为 FFmpeg 软件参考、直连 V4L2 和 Codec2 硬解 Surface。Surface 中斜线产生了重影，左下图块破碎。亮度每隔 4 行、4 列取样，129,600 点中有 6,481 点的绝对误差大于 16，分布在 52 个 128×128 区块。[三路画面](../../evidence/2026-12-09-venus-pixels/avc-1080p-pts233333.png) · [亮度误差分布](../../evidence/2026-12-09-venus-pixels/avc-1080p-pts233333-luma-error.csv)

## 故障边界

在 Codec2 消费 CAPTURE DQBUF 后、交付 Surface 前映射同一图形块。逐平面按相同的 4×4 网格采样 YUV，按相同 PTS 和 Surface、FFmpeg 对比。前 12 帧里，Codec2 与 Surface 的采样值全部一致，其中 8 帧已经偏离软件参考，也未命中该码流的其他参考帧。问题在这一轮已进入图形块，显示合成无法解释这个误差。V4L2 的系统堆 DMA-BUF 对照通过，仍需核对 Codec2 导入的具体缓冲布局、OUTPUT 入口和两条路径的会话配置。[交给 Surface 前的采样](../../evidence/2026-12-09-venus-pixels/pre-surface-pixel-samples.txt)

固定 Codec2 的 V4L2 INPUT 槽与 DMA-BUF 的身份后，1080p AVC 全 I 和含 B 帧样片仍出现坏帧。相关 A/B 仅临时替换运行时组件，基线哈希恢复后再次确认 Binder 服务上线。此前单独 23 字节 AVC 参数集经 4,096 字节 DMA-BUF 提交至 1,048,576 字节 V4L2 平面时报 QBUF 错误。用于扩大过小输入块的 Codec2 候选已构建并启动，合成 A/B 两边都能启动且都能花屏，原始短 CSD 失败未稳定复现。[输入尺寸诊断补丁](../../patches/diagnostic/codec2-v4l2-stage-undersized-input.patch)

启动失败还观察到 Venus `hfi_session_load_res` 返回 HFI `0x1006`。该状态是固件拒绝在当时会话状态执行该操作。帧破损、乱序、少帧及启动失败继续独立记录，尚无共同根因证据。0012 把单独 CSD 合回第一个 VCL 输入并约束 rebind 时的会话释放。0017 把 CSD 改为实例所有。0018 改动 runtime PM、命令等待和销毁路径。开机镜像的前两条没有跨实例共享缓冲，花屏位置早于 Surface 消费。后续仍需追踪每条坏帧的 DPB 回收、缓存同步、CAPTURE flags 和固件配置。

初始尺寸 A/B 中，直连配置 0×0 后驱动实际采用 128×128，接收源变更后仍可逐像素解出前 12 帧。单独把 Codec2 的实际分辨率传给初始 `S_FMT`，使其五组测试均在首个压缩输入 QBUF 失败。应同时核对驱动返回的 `sizeimage` 和 Codec2 分配容量，再判断这一变量的作用。[初始尺寸诊断](../../patches/diagnostic/codec2-v4l2-known-dimensions-test.patch)

| 诊断构建 | SHA-256 |
| --- | --- |
| [扩大过小压缩输入块](../../patches/diagnostic/codec2-v4l2-stage-undersized-input.patch) | `f757411523a3bd35f900515a4964a3e396f82020ba4a015fc22b86bdf819844e` |
| [固定输入槽](../../patches/diagnostic/codec2-v4l2-stable-input-test.patch) | `824cf524f867bd780e427868164893521df1ec10f3abb7153767b5f6fe9ab380` |
| [交给 Surface 以前映射 CAPTURE](../../patches/diagnostic/codec2-v4l2-capture-map-test.patch) | `16d7297efe489201816f19dd38b008a5adbd9fe2ea1c63dd4a6d892686d732f5` |
| 初始尺寸显式传给 V4L2 | `9147bd87a6c218970983c5240bcc56c46037e6d474bc40afe4a8544982f485f4` |
| [FFmpeg 7.1.1 直连 CAPTURE 与初始尺寸对照](../../patches/diagnostic/ffmpeg-7.1.1-venus-capture-dmabuf.patch) | `88f86ae14b48f38f109e6d16f88dfbff9530712e315237b880e347250f79cdd1` |

Codec2 用现有 LineageOS 23 Soong 图单独构建 APEX 内组件库，源文件 `V4L2Decoder.cpp` 的实机快照 SHA-256 为 `d59685d9500ebac6b28e085dd642558dbac05e950020974393fd2915e6564a2b`。测试用库临时 bind mount 到活动 APEX 路径，并重启 `vendor.tb371fc_c2_v4l2`，通过进程映射核实。测试结束卸载挂载并校验基线哈希。编译入口和基线快照见[报告 83](83-2026-12-08-VENUS-CLOUD-MIGRATION.md)。

## 已验证的内核改动

ACK 6.18.65 的 Venus 已从固件事件得到可见区，之后执行 `S_FMT CAPTURE` 会把该区重置为包含对齐填充的尺寸。补丁保留待重配置会话的可见矩形，并让 `S_FMT` 与固件事件用同一实例互斥锁。沿用 0012、0017、0018 和 #15 配置，用 Clang r596125 单独编译 `venus-dec.ko`。使用正在运行的提供方 CRC 验证 126 个导入，保留模块的下游依赖核对通过，编译产物哈希为 `e8fee619b2f321e44a41f135b0bc375775c1301087fe3bd6bf9d2ea847850b92`。[内核补丁](../../patches/ack-61865/0020-media-venus-preserve-decoded-visible-rectangle.patch) · [真机日志](../../evidence/2026-12-09-venus-pixels/crop-device.txt)

临时热换模块后，1080p 和 4K AVC 的 Surface 可见高度由 1088、2176 改为 1080、2160，分配仍保持对齐。两种尺寸都完成 36 帧及 EOS。1080p 抓取窗口仍发现坏帧，4K AVC 全 I 的前 8 帧像素一致。裁剪修复经过真机验证，整体硬解仍为 `PARTIAL`。

## 复现入口与验收范围

用 FFmpeg 7.1.1 与 FPS/PTS 保留的 MP4 样片。先用 [make-venus-fixture.py](../../scripts/los23/host/make-venus-fixture.py) 生成 Annex B 码流和每个访问单元的 PTS。用 Android 36 平台 JAR、JDK 21、D8 构建 [VenusMediaCodecProbe.java](../../scripts/los23/host/VenusMediaCodecProbe.java)。探针可选软件 ByteBuffer、软件 ImageReader Surface、硬件 ByteBuffer 和硬件 ImageReader Surface。按照 YUV 平面的实际 row/pixel stride 读取可见区域，统一为 I420。用 [check-venus-pixels.py](../../scripts/los23/host/check-venus-pixels.py) 按 PTS 对照 FFmpeg 软件解码，并逐帧记录 PSNR、SSIM、错序和缺失。真机直连使用 FFmpeg ARM64 的 `h264_v4l2m2m` 和 `hevc_v4l2m2m`，按可见尺寸裁剪并用 `showinfo` 采集 PTS。

当前有画面对照、分层定位及可见裁剪热换证据。未通过整体画面修复、可读硬件 ByteBuffer、所有组合的连续播放、相册和 VLC 应用内端到端播放/拖动、冷启动后的复验与长期资源统计。相册原片的直接像素测试通过上述探针完成，应用内显示仍需单独验收。本轮未将任何诊断库写入系统分区。
