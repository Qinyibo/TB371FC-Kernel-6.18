# Venus、DMA-BUF 和 IOMMU

- 控制器：Qualcomm Venus V4L2、SM8250 IOMMU、DMA-BUF heaps、Codec2。
- 来源：`patches/ack-61865/0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch`、`patches/ack-61865/0017-media-venus-decoder-session-csd.patch`、`patches/ack-61865/0018-media-venus-streaming-lifecycle.patch`、`patches/ack-61865/0020-media-venus-preserve-decoded-visible-rectangle.patch`、`android/c2-v4l2/`、`docs/PORTING/60-2026-12-06-VENUS-H264.md` 至 `90-2026-12-09-VENUS-PICTURE-CORRECTNESS.md`。
- 有效修复：session 生命周期、分离 CSD、DMA-BUF 重新绑定、IOVA 诊断和可见裁剪矩形。
- 依赖：匹配 `venus.mdt` 及分段固件、V4L2 节点、DMA-BUF heap、Codec2 服务和 vendor media profile。
- 实机：H.264/HEVC、surface、连续 session、DMA-BUF identity、图片像素和断流回收。
- 跨 ROM：`android/c2-v4l2` 是共用层，Codec2 service、media codec XML、SELinux 和 vendor 配置在 `os/<rom>`。
- 状态：历史媒体链路 `PARTIAL`。v2 已校验完整固件，并恢复 1b5ce456 输入同步组件。短片 288 帧完全匹配，默认 HEVC 4K Surface 240 帧 EOS。长片逐帧抓取与持续负载仍为 PARTIAL。
