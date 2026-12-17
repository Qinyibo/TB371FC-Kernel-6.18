# TB371FC Venus 硬解画面与会话释放交接

## 最新实机状态：压缩输入同步已持久化

2026-12-09 北京时间，TB371FC `device-01` 在 A 槽刷入 `super-sync.img` 并重新进入 Android。该镜像以设备同哈希的 vendor EROFS 为基线，仅替换 `tb371fc-c2-v4l2/lib64/libv4l2_codec2_components.so`。解包对照 2943 项，文件权限、属主、设备号和扩展属性均一致。复用设备同哈希的 `system_a`。启动后回读的 vendor SHA-256 为 `bb88079fefb7575150fe697101e5f58b4223688966ff79b17fa04a199bd4e923`，加载的 Codec2 库 SHA-256 为 `1b5ce456b7bf8b2e780acebd7a76eb4cd1b9d3163224ccbf0a12f0638d985bdc`，服务自动注册。以下旧镜像和临时挂载记录保留为历史基线。

- 1080p 和 4K 的 AVC、HEVC 全 I 帧与 I/P 样片，每组 36 帧，8 组均全帧按 PTS 对照 FFmpeg，像素完全一致且全部收到 EOS。两段 1080p AVC 相机原片分别 166/166、164/164 帧完全一致，均收到 EOS。
- 4K HEVC 长样片用不抓图的 Surface 探针通过 240/240 + EOS。逐帧抓取轮在输出 196 帧后超时，当时输入 201/240，尚未送出输入 EOS。已输出的 196 帧连续且像素一致。另有首包队列取消的记录。长码流稳定性仍为 `PARTIAL`。
- 4K HEVC 实际播放中，相册进度条从约 1 秒拖至约 5 秒，显示目标画面并停在暂停态。VLC 拖动后截图在 6/8 秒，仍在播放。两款应用的完整码流矩阵与播放丢帧统计仍待验收。

追加 VLC 复验覆盖四种组合，均确认使用 Venus。4K AVC 和 HEVC 拖动后画面正常。两段循环封装的 1080p AVC、HEVC 合成样片在 VLC 和相册出现彩色横纹，VLC 在拖动前即可复现。未改动的另一段 1080p AVC 对照样片在两款应用的抓图正常。两段源 MP4 在 Mac 上以 FFmpeg 软件解码后逐帧与 36 帧原始参考重复序列一致。同一 VLC 播放期间从 CAPTURE DQBUF 后导出的 DMA-BUF 对 AVC 214 帧、HEVC 225 帧逐帧哈希均匹配相应参考画面时间戳，正常 AVC 对照 216 帧中 215 帧匹配；诊断读取使播放落后，因此这些数量不代表正常播放丢帧率。横纹仍出现在 SurfaceView 截图中，问题已定位到 CAPTURE 之后的图形导入、合成或显示路径，具体环节尚未区分。详见[Surface 显示调查](evidence/2026-12-09-venus-pixels/surface-rendering-investigation.txt)。应用总丢帧尚未量化。

**日常 VLC 播放正常（用户实机反馈，2026-12-09）**。用户在日常播放中未遇到异常，只在拖动本项目拼接测试片时遇到异常。普通视频的硬解路径和丢帧尚待独立复验。真机复测中，原拼接 1080p AVC 和固定 GOP 重编码候选在拖动前均出现横纹，拼接片的画面与拖动验收仍为 `PARTIAL`。

[刷写与逐帧对照证据](evidence/2026-12-09-venus-pixels/vendor-sync-persistent.txt) · 本地镜像、原始日志和截图位于 `artifacts/2026-12-09/venus-vendor-sync/`。

## 当前实机与镜像

2026-12-09 北京时间，TB371FC `device-01` 在 A 槽正常进入 ACK 6.18.65 #15、LineageOS 23 / Android 16，`sys.boot_completed=1`。沿用普通 `boot_a`、`dtbo_a`、原生 UFS `super`、`userdata` 和 `metadata` 的主线方案。实机当前使用编译基线 `c22205f6c5bc5c483d45ffd8d39340a505976a2a` 加 0012、0017、0018、0020 和 0021 的解码模块。

| 项目 | SHA-256 |
| --- | --- |
| 实机 `boot_a` 的前 79,478,784 字节 | `9f2bb0a85477be1ff90a890af91b7de49f77fdaf90d002b42e140c87eb890579` |
| `venus-dec.ko` | `0f147c70b9db4d9528141355946c60c144a664f939f314d08ecd3efdd2c3e713` |
| `dtbo_a` 全分区 | `b376a4e8f1a8f81e99baa8bec74615e0b2bf1b7bfdecbcb360dcc763dc596056` |
| `vendor_a` 逻辑卷 | `5290a0550075d820437b08b15c64de9bb822d461e512de96814c0beae7508f1f` |
| 原有基线 `boot_a-0018.img` | `98d2a81b6b0884c33437da73d51c7ab1d867c93f2bc910e46157a9263e8a2b60` |

仅通过 Fastboot 写入 `boot_a`，预检得到 `spinel`、A 槽、`unlocked: yes`、剩余启动尝试 5 次。Fastboot 自动尝试读取 `super` 的前 1 MiB，bootloader 返回 unknown command，随后 `boot_a` 发送、写入和重启均成功。回读镜像哈希一致。关机断电后的冷启动尚未单独复验。启动槽位仍需核对成功标记。原镜像保存在本地 `artifacts/2026-12-08/runtime-0018/boot_a-0018.img`，新镜像位于 `artifacts/2026-12-09/venus-runtime-0019/session-close-boot/boot_a-session-close.img`。刷写边界与救援入口使用[主线交接](HANDOFF-2026-12-05-ACK618-UFS.md)。

## 已通过的修复

- **可见裁剪区**。`S_FMT CAPTURE` 保留固件上报的可见矩形，实机 1080p、4K AVC 的可见高度修正为 1080、2160，CAPTURE 分配高度继续按硬件对齐。两组热换测试各完成 36 帧及 EOS。1080p 播放仍可出现坏像素。[补丁 0020](patches/ack-61865/0020-media-venus-preserve-decoded-visible-rectangle.patch) · [真机验证](evidence/2026-12-09-venus-pixels/crop-device.txt)
- **固件会话泄漏**。旧驱动在 `REQBUFS` 创建固件会话，若最后关闭时没有挂接任何 DMA-BUF，VB2 无法调用 buffer cleanup 来结束会话。使用相同的无 `QBUF` 真机探针，基线第 25 次得到 `EIO`，HFI 报告 `0x5 HFI_ERR_SYS_MAX_SESSIONS_REACHED`。0021 在关闭时明确回收这类会话，并覆盖 STREAMOFF 错误后残留的 streaming 标志。候选热换验证 48/48，刷机启动后再验证 32/32，无新增 HFI 错误或 IOMMU fault。旧版达到上限后再次卸载 Venus core 时 ADB 掉线，平板随后重启进入 Android，pstore 未提供原因。之后验证只热换解码模块。[补丁 0021](patches/ack-61865/0021-media-venus-release-unattached-decoder-sessions.patch) · [会话压力测试](evidence/2026-12-09-venus-pixels/session-close-device.txt)

## 持久化修复前的硬解花屏记录

在 `DCIM/Camera` 找到两段相机原片。均为 1920×1080、约 30 fps、H.264 Constrained Baseline Level 4.1，分别 166、164 帧。原基线的硬解 Surface 在两片都返回完整帧数及 EOS，前四帧像素一致，第五帧起均能检测到损坏。两片软件 Surface 和直连 V4L2 的前 16 帧均与 FFmpeg 逐像素一致。新内核热换后，两片依旧交付 166、164 帧。第一片前 12 帧全部一致，第二片前四帧一致，余下 8 帧仍出现差异，最低 PSNR 28.52 dB。尚未确认用户报告的原始 4K 视频具体文件。4K AVC/HEVC 的合成样片中已各有 Surface 坏帧证据。[原片脱敏证据与逐帧矩阵](docs/PORTING/90-2026-12-09-VENUS-PICTURE-CORRECTNESS.md)

Codec2 取出 V4L2 CAPTURE 缓冲后、交给 Surface 前，读取的坏像素和最终 Surface 一致，坏像素出现于 CAPTURE 取出时。直连 V4L2 在相关样本上的 MMAP CAPTURE 与系统堆 DMA-BUF CAPTURE 都能得到正确像素。固定 V4L2 OUTPUT 槽的 DMA-BUF 身份仍可花屏。直接把分辨率传给 Codec2 的 `S_FMT` 会增大 V4L2 要求的压缩输入平面，单独尝试时触发首包 QBUF 失败。HFI 初始化错误、4K 丢帧和画面损坏分别记录。

## Codec2 花屏修复候选

在已刷入 0020/0021 的同一设备上，临时替换 Codec2 组件库，只给压缩输入增加 QBUF 前成对的 `DMA_BUF_IOCTL_SYNC START/END | WRITE`。当前 C2 DMA-BUF allocator 在 CPU 写入 mmap 后只做 munmap，压缩数据缺少给 Venus 的缓存同步。补同步后，原来在相同 PTS 花屏的两段相机原片，各自前 16 帧与 FFmpeg 逐像素一致，PSNR 为无穷、SSIM 为 1.0。4K HEVC 合成样片的前 16 帧也逐像素一致。相机片分别输出 166、164 帧并收到 EOS，4K HEVC 输出 240 帧并收到 EOS。像素比对范围是每片前 16 帧。[Codec2 修复候选](patches/diagnostic/codec2-v4l2-sync-compressed-input.patch) · [复核证据](evidence/2026-12-09-venus-pixels/codec2-input-sync-ab.txt)

测试库 SHA-256 为 `1b5ce456b7bf8b2e780acebd7a76eb4cd1b9d3163224ccbf0a12f0638d985bdc`，云端文件 `libv4l2_codec2_components-input-cpu-sync.so`，本地副本 `artifacts/2026-12-09/venus-runtime-0019/codec2-input-cpu-sync.so`。上述候选测试结束后曾撤掉临时挂载并恢复原库，属于持久化之前的历史状态。当前库已按本交接开头所述持久化进 vendor，实机哈希为 `1b5ce456b7bf8b2e780acebd7a76eb4cd1b9d3163224ccbf0a12f0638d985bdc`。持久化同步修复通过原片逐帧对照的范围见前述记录；本段拼接测试片的 Surface 横纹另行跟踪，尚无修复结论。

对完整分辨率和码流矩阵的验收结果仍为 `PARTIAL`。同时试过初始尺寸与压缩输入平面扩容的组合，云端已编译，SHA-256 为 `ebbe255f2bf794290c9b6efd97044285d952e14cf587305845860359a83f0f64`，本轮未上机。直连工具改成 OUTPUT 与 CAPTURE 同时走 DMA-BUF 时，当前工具在提交压缩包时报 EINVAL，该轮没有可判定画面。

## 接力测试

1. 用已有原片和合成样片确认每个候选的实际坏帧、PSNR/SSIM、PTS 顺序、总帧数及 EOS。可访问输出通过 [MediaCodec 探针](scripts/los23/host/VenusMediaCodecProbe.java) 统一成 I420，再用[像素比较脚本](scripts/los23/host/check-venus-pixels.py)按 PTS 对照。输入样片制作用[码流提取脚本](scripts/los23/host/make-venus-fixture.py)。
2. 以压缩输入同步候选为下一轮起点。先验证相同基线和候选的完整像素窗口，复核同步调用对吞吐与功耗的影响，再按原生 UFS 路线持久化 Codec2 库。硬解 ByteBuffer 仍需单独复测并查清错误。
3. 保持硬解 `PARTIAL`，直到 1080p/4K AVC/HEVC 真机画面、ByteBuffer、相册/VLC 播放、拖动与反复打开、分辨率切换、断电后冷启动复验全部完成。重复少帧和整机重启风险要分别对照。当前 0021 已验证的范围为 Venus 会话释放。
4. SSH 构建机可通过当前交接中用户指定的旧服务器与既有 SSH 公钥进入。隔离产物在 `/hy-tmp/tb371fc-picture-20261209.XouwrjTE`。ACK 源码在 `/root/ack618-venus-diag/src`，#15 准备输出复制至该隔离目录的 `crop-build`。用 Clang r596125、`ARCH=arm64 LLVM=1 LOCALVERSION=+` 外部编译仅含 `vdec.o vdec_ctrls.o` 的 Venus 解码子模块。现有 [ABI 校验入口](scripts/los23/host/check-venus-module-abi.py)对照活动模块确认 127 个解码模块导入。镜像替换器只改 ramdisk 的 `lib/modules/venus/venus-dec.ko`，已做回解包及反向替换检查。Codec2 基线源码与 [Soong 入口](scripts/los23/native/run-venus-ninja.sh)仍在原工作区。
