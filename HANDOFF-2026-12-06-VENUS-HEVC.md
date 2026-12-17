# 2026-12-06 视频硬解交接：Venus AVC/HEVC 持久化全路径验收完成

## 12 月 6 日候选结论

- **验证状态**：`DEVICE_VERIFIED`（AVC/H.264 与 HEVC/H.265 硬件解码已在冷启动免手动状态下通过全路径 60/60 + EOS、自动选型与真实解码帧画质核验，且 144Hz 显示与既有外设基线零回归）。
- **测试设备**：匿名标识 `device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）。
- **唯一有效路线**：ACK `6.18.65-tb371fc-android16-firststage+` + 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（LineageOS 23 / Android 16）。`recovery_a` 永久保留原厂 TWRP，未触碰。

## 本阶段已完成的关键修复与集成

1. **内核驱动补丁**（[0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch](patches/ack-61865/0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch)）：
   - 修复 `vdec_buf_cleanup()` 在 `V4L2_MEMORY_DMABUF` 换绑槽位 0 时 `inst->buf_count` 瞬时归零误调 `vdec_session_release(inst)` 导致 `event session error 1004` 的主线 Bug；
   - 在 `vdec.c` 内部实现零 ABI 变更的 16-slot CSD 缓存表，将初始化阶段分离提交的纯 H.264/HEVC CSD 包自动合并到首个含 VCL slice 的帧前送入 Venus 固件。
2. **AIDL V4L2 Codec2 组件修复**（[codec2-v4l2-fix-noshow-and-dmabuf-slot-reuse.patch](patches/diagnostic/codec2-v4l2-fix-noshow-and-dmabuf-slot-reuse.patch)）：
   - 禁用 `V4L2DecodeComponent::detectNoShowFrameWorksAndReportIfFinished`，解决 HEVC 59/60 丢帧；
   - 绕过内联 `VideoFramePool::shouldDropBuffer` 误丢弃并在 `V4L2Decoder::onVideoFrameReady()` 复用空闲 CAPTURE slot，解决 ByteBuffer 22–23 帧停滞。
3. **持久化打包与冷启动零干预**（[pack-ack618-ufs-cloud.sh](scripts/los23/native/pack-ack618-ufs-cloud.sh)）：
   - 集成 Venus 固件、V4L2 Codec2 库、独立 VINTF 声明、`media_codecs_c2.xml` 注册（移除不可用的 `c2.qti.avc/hevc.decoder`）及 `/vendor/etc/init/init.tb371fc.video.rc`；
   - 通过 `on post-fs-data` 将服务可执行文件复制至 `/data/misc/tb371fc-c2-v4l2-service`（`unrestricted` linker namespace）避开高通旧 Gralloc mapper 冲突，实现开机自动注册 `android.hardware.media.c2.IComponentStore/v4l2`。

## 实机验收摘要与镜像哈希

- 详细验收报告：[61-2026-12-06-VENUS-AVC-HEVC-PERSISTENT-VERIFIED.md](docs/PORTING/61-2026-12-06-VENUS-AVC-HEVC-PERSISTENT-VERIFIED.md)
- 脱敏原始证据：[2026-12-06-venus-codec2-persistent-verified.txt](evidence/android/2026-12-06-venus-codec2-persistent-verified.txt)
- 镜像 SHA-256：
  - `boot_a.img`: `9b9ad6b84508aed35d25cdc79aea319ebab4298464a4f3dea6e51ffeb786ef09`（含 Venus 硬解 + `0013` 息屏 USB 修复 + 四扬声器 DTB/Q6AFE TDM；`#10`）
  - `dtbo_a.img`: `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
  - `vendor-ufs.raw`: `832fe720200f67bf40fe0e7fab90bfbb60db89adebca8110faf9211f70fdb86f`
  - `super.img`: `7fc0ed19248f6e44351af12b0f113d0a84369d4f0d3404157e2911709f491448`
- 冷启动免手动通过项：
  - `MediaCodec.createDecoderByType("video/avc")` -> `c2.v4l2.avc.decoder`；`video/hevc` -> `c2.v4l2.hevc.decoder`
  - AVC / HEVC × Surface (`render=true`) / ByteBuffer × 分离 CSD / Inline CSD 全部 `60/60 + EOS`
  - 导出第 30 帧 PNG 画面清晰无花屏，Venus IRQ `4 -> 634 -> 1269`，`dmesg` 零错误
  - 息屏 USB 持续在线（[62-2026-12-06-USB-SCREEN-OFF-DISCONNECT-FIX.md](docs/PORTING/62-2026-12-06-USB-SCREEN-OFF-DISCONNECT-FIX.md)）：息屏 `Dozing` 30 秒 10/10 保持 `configured/high-speed`，无 `HS-PHY not in L2`（拔线后自动 `pm_relax` 恢复 `s2idle`）
  - 四扬声器冷启动发声（[63-2026-12-06-FOUR-QS-SPEAKERS-COLDBOOT-VERIFIED.md](docs/PORTING/63-2026-12-06-FOUR-QS-SPEAKERS-COLDBOOT-VERIFIED.md)）：4× TFA9894（`0x34..0x37`）`QS_INDEX_OK`、`CALIBRATION_OK`、`TB371FC_GROUP: all four unmuted`，32 位 `audio.primary.kona.so` 开机自载，用户实机听音通过
  - 144Hz（`144.00002 Hz`）、SLPI/ADSP `running`、AP500U 手写笔、触控、POGO 键盘/触控板、`wlan0`、USB ADB 均无回归

## 后续实机记录

- 双摄、后摄自动对焦、闪光灯、1080p 录像和相册回放已验收。该录像路径使用系统 `c2.android.avc.encoder`。[报告 69](docs/PORTING/69-2026-12-07-DUAL-CAMERA-AND-REAR-AF.md)、[报告 70](docs/PORTING/70-2026-12-07-FLASH-LED-VIDEO-REC-AND-FLICKER-FIX.md)
- 板载麦克风已通过系统录音机实录。用户已确认蓝牙 A2DP 和 Type-C 耳机播放。[报告 66](docs/PORTING/66-2026-12-06-ONBOARD-MIC-AND-USB-AUDIO.md)、[12 月 7 日外设交接](HANDOFF-2026-12-07-GOODIX-FINGERPRINT.md)
- 12 月 8 日 #15 候选的 1080p AVC 硬解通过完整帧数与 EOS。4K HEVC 能完整输出，重复运行仍偶发停滞或少帧。[当前硬解交接](HANDOFF-2026-12-08-VENUS-DMAHEAP.md)
