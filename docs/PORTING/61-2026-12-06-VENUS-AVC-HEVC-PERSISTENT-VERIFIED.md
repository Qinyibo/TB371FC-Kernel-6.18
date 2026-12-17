# 61. ACK 6.18.65 + Android 16 Venus AVC/HEVC 硬解全路径闭环与持久化冷启动验收

- 日期：2026-12-06（CST）
- 验证层级：`DEVICE_VERIFIED`（实机 `device-01`，Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- 实机脱敏证据：[2026-12-06-venus-codec2-persistent-verified.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-06-venus-codec2-persistent-verified.txt)

## 一、本阶段解决的 3 项历史硬解问题与 1 项持久化关键发现

对应前序交接文档 [HANDOFF-2026-12-06-VENUS-HEVC.md](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/HANDOFF-2026-12-06-VENUS-HEVC.md) 遗留的全部阻塞项，已逐一查明根因并完成修复与持久集成：

1. **HEVC 59/60 丢帧（`ts=150000` 被误杀）**：
   - **根因**：Android 16 AIDL V4L2 Codec2 参考库 `libv4l2_codec2_components.so` 中的 `V4L2DecodeComponent::detectNoShowFrameWorksAndReportIfFinished`（`0x22f20`）把 HEVC B 帧重排帧误判为 VP9/AV1 no-show frame 提前丢弃。
   - **修复**：禁用 H.264/HEVC 的 no-show frame 丢弃判定（首指令改为 `ret`），恢复完整 60/60 帧。
   - **归档参考补丁**：[codec2-v4l2-fix-noshow-and-dmabuf-slot-reuse.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/diagnostic/codec2-v4l2-fix-noshow-and-dmabuf-slot-reuse.patch)

2. **ByteBuffer 模式 22–23 帧停滞**：
   - **根因**：`C2BasicGraphicBlockPool` 在 ByteBuffer 模式下每次分配全新 DMA-BUF ID，触发内联于 `VideoFramePool::getVideoFrameTask()`（`0x49860`）的 `shouldDropBuffer` 拦截丢弃，并在 `V4L2Decoder::onVideoFrameReady()`（`0x3499c`）报 `Got more different blocks than we have V4L2 buffers for.`。
   - **修复**：绕过 `shouldDropBuffer` 误拦截，并在 `onVideoFrameReady()` 中回退调用 `mOutputQueue->getFreeBuffer()` 复用空闲 V4L2 CAPTURE 槽位。

3. **分离 CSD 路径超时与 DMABUF 换绑误销毁 HFI session**：
   - **根因 A（主线内核 Bug）**：在 `drivers/media/platform/qcom/venus/vdec.c` 的 `vdec_buf_cleanup()` 中，当 `V4L2_MEMORY_DMABUF` 槽位 0 复用换绑新 DMA-BUF fd 时，`vb2` 先调用 `buf_cleanup` 使 `inst->buf_count` 瞬时降为 `0`，原判断 `if (!inst->buf_count)` 误调用 `vdec_session_release(inst)` 销毁运行中的 HFI session，引发 Venus 固件报 `event session error 1004 (HFI_ERR_SESSION_INVALID_SESSION_ID)`。
   - **根因 B（分离 CSD）**：Venus 固件在 `VENUS_DEC_STATE_INIT` 下要求首个提交包同时包含 CSD（SPS/PPS/VPS）与首个含 VCL slice 的帧，单独提交纯 CSD 包会被丢弃或停滞。
   - **修复**：
     - `vdec_buf_cleanup()` 增加 `&& !inst->streamon_out && !inst->streamon_cap` 保护；
     - 在 `vdec.c` 内部使用 16-slot 静态缓存表（不改动 `core.h` 的 `struct venus_inst`，保持与 `venus-core.ko` 的 `MODVERSIONS` ABI/CRC 完全兼容）缓存初始化阶段不含 VCL slice 的纯 H.264/HEVC CSD 包（最大 8KB），立即完成返回并在首个含 VCL slice 的帧前自动合并送入 Venus 固件。
   - **归档标准内核补丁**：[0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/ack-61865/0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch)

4. **持久化冷启动 `linkerconfig` namespace 与 Gralloc 分配冲突**：
   - **发现**：将 `android.hardware.media.c2-service-v4l2` 放在 `/vendor/...` 或 `/apex/...` 下直接由 `init` 启动时，Android 16 `linkerconfig` 会强制套用受限 namespace，导致缺少 `/apex/com.android.i18n/lib64/libandroidicu.so` 或加载旧版高通 `android.hardware.graphics.mapper@4.0-impl-qti-display.so`，与本机运行的 `android.hardware.graphics.allocator-service.minigbm` 冲突，触发 `GraphicBufferAllocator: Failed to allocate (176 x 160)`。
   - **解决**：在 `/vendor/etc/init/init.tb371fc.video.rc` 的 `on post-fs-data` 阶段将 51KB 的服务可执行文件复制到 `/data/misc/tb371fc-c2-v4l2-service`（非 `/vendor`、非 `/apex` 路径，运行在 `unrestricted` namespace），并以 `LD_LIBRARY_PATH=/system/lib64:/vendor/lib64:/apex/com.android.hardware.media.c2.v4l2/lib64` 启动，不修改 `/system` GSI 分区即可实现冷启动零干预自启与 `minigbm` 正常分配。

## 二、持久化集成入口与产物哈希

- 统一云端打包入口：[pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)（默认 `ENABLE_VENUS=1`）
- 打包集成清单：
  - `/vendor/firmware/qcom/tb371fc/venus.*`（运行态与 SSR 固件）
  - `/vendor/tb371fc-c2-v4l2/`（含 HEVC `libv4l2_codec2_common.so`、`fix4` `libv4l2_codec2_components.so`，删除冲突的 `libstagefright_foundation.so`）
  - `/vendor/etc/vintf/manifest/android.hardware.media.c2-v4l2.xml`（声明 AIDL `android.hardware.media.c2.IComponentStore/v4l2`）
  - `/vendor/etc/media_codecs_c2.xml`（注册 4K `c2.v4l2.avc.decoder` 与 `c2.v4l2.hevc.decoder`，移除不可用的 `c2.qti.avc/hevc.decoder`）
  - `/vendor/etc/init/init.tb371fc.video.rc`（冷启动权限、bind mount、属性、复制并启动 `vendor.tb371fc_c2_v4l2`）
- 本轮验收镜像 SHA-256：
  - `boot_a.img`: `4fa2be67aee8757331a0a5e8b308c86b09798f6e512e0b3a90de1ccb7a5ea9a9`
  - `dtbo_a.img`: `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
  - `vendor-ufs.raw`: `2cfc40d9cccf38165ccc95743063d320bbd33d4c6a7506a08b67a797d930897a`
  - `super.img`: `defc973f6384e7d912f58734a08c40dbf597e371b81d7062254c183fab08c8a5`

## 三、冷启动免手动实机验收汇总

| 验收项目 | 结果 | 关键证据 |
| --- | --- | --- |
| 冷启动免手动服务自启与注册 | `DEVICE_VERIFIED` | `tb371fc-c2-v4l2-service`（PID 663）自启，`IComponentStore/v4l2: found`，`hal=aidl ccodec=4 svc=running` |
| 系统默认解码器自动选型 | `DEVICE_VERIFIED` | `MediaCodec.createDecoderByType("video/avc")` -> `c2.v4l2.avc.decoder`；`video/hevc` -> `c2.v4l2.hevc.decoder` |
| AVC 分离 CSD + Surface (`render=true`) | `DEVICE_VERIFIED` | `EOS rawOutputs=61 countedFrames=60 inputRows=62/62` |
| AVC 分离 CSD + ByteBuffer | `DEVICE_VERIFIED` | `EOS rawOutputs=61 countedFrames=60 inputRows=62/62` |
| HEVC 分离 CSD + Surface (`render=true`) | `DEVICE_VERIFIED` | `EOS rawOutputs=61 countedFrames=60 inputRows=61/61` |
| HEVC 分离 CSD + ByteBuffer | `DEVICE_VERIFIED` | `EOS rawOutputs=61 countedFrames=60 inputRows=61/61` |
| AVC / HEVC Inline CSD + Surface | `DEVICE_VERIFIED` | 均 `EOS rawOutputs=61 countedFrames=60` |
| 真实解码像素图像核验 | `DEVICE_VERIFIED` | 导出第 30 帧 `avc_frame30.png` / `hevc_frame30.png`，画面清晰色彩准确无花屏；Venus IRQ `4 -> 634 -> 1269`，`dmesg` 零错误 |
| 基线无回归 | `DEVICE_VERIFIED` | 144Hz（`144.00002 Hz`）、SLPI/ADSP `running`、触控/AP500U 手写笔/POGO 键盘触控板、`wlan0`、USB ADB 均正常 |
