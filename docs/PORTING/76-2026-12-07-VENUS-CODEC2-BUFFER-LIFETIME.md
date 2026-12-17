# 76 · TB371FC Venus Codec2 缓冲区生命周期

2026-12-07 北京时间，`device-01`，ACK 6.18.65 `#15`、普通 A 槽、机内 UFS。基线协作提交 `75af1d0414cbd997dad014fae8e23c86d7aae076`，保持已部署的 `super` `e7477909c0ffd49f941af7d431e9863cd01858aecfcb71998180705f8736d8f4`。日用打包默认 `ENABLE_C2_V4L2=0`。

## 当前状态

- 新的 Codec2 修复为**源码补丁，设备二进制未构建或部署**。精确基线重新解包后，三份补丁按顺序重放成功。抽取补丁后的退出路径，用宿主 C++ 桩模拟了 6 个场景。
- `DEVICE_VERIFIED` 的范围仅为既有 `/dev/video14` 上 1920×1080 AVC 和 3840×2160 HEVC 的 `S_FMT`、事件订阅及 `REQBUFS`；每档返回 16 个 OUTPUT DMA-BUF 槽，本轮没有向 Venus 提交码流。
- 上下文报告的 1080p 故障先报 OUTPUT_MPLANE `VIDIOC_DQBUF failed`，异常退出后发生 VCODEC SMMU 访问故障并重启。首个 `DQBUF` 失败的内核 errno 仍缺，1080p/4K 解码和故障后的真实 DMA 停止仍待候选实机验证。

## 源码改动

固定基线为 [Raspberry Vanilla Android 16 V4L2 Codec2](https://github.com/raspberry-vanilla/android_external_v4l2_codec2/tree/eb594b7f46997c7d5f3fe8bf36011b507b0746dc) 的 `eb594b7f46997c7d5f3fe8bf36011b507b0746dc`。源码归档 SHA-256 为 `5868ee4026737b77cfc14845881a85bc57804b68820d2868c49680c30ca880c2`。

1. 应用 [未知编码尺寸补丁](../../patches/diagnostic/codec2-v4l2-unknown-coded-size.patch)。
2. 应用 [既有 AVC/HEVC 短样片修复](../../patches/diagnostic/codec2-v4l2-fix-noshow-and-dmabuf-slot-reuse.patch)。本轮只把该补丁的 no-show hunk 对齐固定基线中的真实变量与上下文，保留既有补丁意图。
3. 应用 [解码器 DMA-BUF 生命周期补丁](../../patches/diagnostic/codec2-v4l2-decoder-buffer-lifetime.patch)。Codec2 保留已提交的输入块，直到输入 DQBUF 或停止两个队列。flush 停止轮询及 OUTPUT/CAPTURE 后才回调上层和丢弃图形块。组件 stop 先销毁 decoder，再报告放弃的工作。出错时先试停两个队列，再上报错误。STREAMOFF 失败时关闭 V4L2 fd，随后清理用户空间队列状态。分辨率变化时检查旧 CAPTURE 队列停止和缓冲释放的结果，再配置新格式。DQBUF 日志补充 errno、队列类型、待处理数量和 plane 数量。

内核 `vdec_stop_streaming()` 的 VB2 回调返回类型为 `void`。后续真机需要核对 HFI flush 或 abort 是否确实完成，单独看到 STREAMOFF 返回成功无法证明固件已经停止访问该映射。

## 验证与复现

- [宿主 C++ 桩验证](../../evidence/2026-12-07-venus-lifetime/host-lifetime-test.txt) 直接抽取已打补丁的 `stopQueues()`、`flush()`、`onError()` 和组件 `stopTask()`，以 C++17 编译并驱动正常退出、STREAMOFF 双方向故障、STREAMON 故障、轮询停止故障和组件停止。
- [实机格式探测](../../evidence/2026-12-07-venus-lifetime/device-format-probe.txt) 使用 [V4L2 probe](../../scripts/los23/host/venus-codec2-v4l2-probe.c)。用 `aarch64-linux-gnu-gcc -O2 -static -Wall -Wextra -Werror` 构建并 strip，二进制 SHA-256 为 `b38ac98c3a6a71edc7ca210b2cd9c7e8b574e4119bc5dd1c9087daae19af1abd`。以 `/dev/video14 1080p`、`/dev/video14 2160p-hevc` 调用。两个新模式均在 STREAMON 前结束。设备 boot ID 保持不变。
- 现有云机有内核和 ARM64 编译器，未找到兼容的 Android Soong 构建树。在匹配当前 LineageOS 23 的 Android 16 树中，将固定源码置于 `external/v4l2_codec2`，依上述顺序应用补丁。选定设备的 vendor 构建目标后，构建 `com.android.hardware.media.c2.v4l2`，统一取出同一构建的服务、`libv4l2_codec2_components`、`libv4l2_codec2_common` 和匹配依赖。候选用显式选择的 Codec2 组件验证，日用默认继续软解。
- 真机验收使用 1080p AVC 和 4K HEVC，对比软解和候选，在 Surface 播放、拖动、退出和重新进入时记录帧/EOS、首个 DQBUF errno、HFI flush/abort 和重启状态。既有短样片保留为回归对照。仓库本机目录未找到报告 70 点名的那份 1080p 实录 MP4。
