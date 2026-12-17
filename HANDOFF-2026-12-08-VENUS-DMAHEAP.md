# TB371FC Venus 硬解交接（2026-12-08 北京时间）

最新镜像、会话泄漏修复与花屏接力见 [2026-12-09 交接](HANDOFF-2026-12-09-VENUS-PICTURE.md)。

## 2026-12-09 逐帧画面验收

硬解继续标记为 `PARTIAL`。最初把 MediaCodec 帧数和 EOS 作为流转证据，两段相机原片在完整帧数和 EOS 下仍已复现坏帧。坏像素在 Codec2 取到 CAPTURE DMA-BUF 后就存在，早于交给 Surface。相同访问单元在软件、直连 V4L2 MMAP 和直连系统堆 DMA-BUF CAPTURE 的已抓取窗口像素一致。Venus 内核可见裁剪修复已通过 1080p 与 4K AVC 热换验证，花屏仍待修复。基线镜像、画面、PTS、诊断构建哈希及复现入口见[报告 90](docs/PORTING/90-2026-12-09-VENUS-PICTURE-CORRECTNESS.md)。

## 实机状态

当前候选验证状态为 `PARTIAL`。TB371FC（`device-01`，SM8250，Fastboot product `spinel`）在 A 槽运行 ACK 6.18.65 `#15` 与原生 UFS LineageOS 23 / Android 16。ADB 在线，`sys.boot_completed=1`。上一轮普通重启曾因 A 槽重试次数耗尽进入 fastboot，执行 `fastboot set_active a` 后重试次数恢复至 7 并重新进入 Android。最新检查中 Boot HAL 仍报告 A 槽未标记成功，`bootctl is-slot-marked-successful 0` 输出 `0`、退出码 `70`。下次重启前先复核该状态。

同日的[稳定性审计](docs/PORTING/84-2026-12-08-UFS-STABILITY-AUDIT.md)再次确认 Android 已正常启动，并归档 `update_verifier` 的启动期槽位查询日志、发布验收范围和本地打包结果。

- 持久化配置 `debug.c2.use_dmabufheaps=1` 让 Codec2 通过 `/dev/dma_heap/system` 分配压缩输入缓冲。原 ION 路径首包由 `tb371fc_qseecom_compat` 导出，Venus 在访问 `0xfe800000` 时触发 SMMU fault。切换后默认解码器自动注册，首包故障消失。
- 默认 Venus 组件已完整解出 176×144 AVC 60/60、640×360 HEVC 300/300、1920×1080 AVC 240/240，均收到 EOS。小样片 AVC 曾偶发少一帧或 `VIDIOC_STREAMON` 失败。
- 同一段 3840×2160 HEVC 两次达到 240/240 + EOS。失败轮出现第 2、115、175 帧停滞和一次 239 帧后收到 EOS。Surface 探针统计解码输出，当前镜像的实际屏幕画面仍待验收。

详细镜像哈希、刷写记录、样片和实机证据见[报告 82](docs/PORTING/82-2026-12-08-VENUS-DMAHEAP-PERSISTENCE.md)与[脱敏日志](evidence/2026-12-08-venus-soong/venus-dmaheap-persistence.txt)。12 月 6 日的[硬解交接](HANDOFF-2026-12-06-VENUS-HEVC.md)记录的是此前 `#10` 镜像的小样片验收。原生 UFS 路线及外设基线见[主线交接](HANDOFF-2026-12-05-ACK618-UFS.md)。

## 已通过实机验收的功能

以下验收对应各报告记录的镜像。当前 #15 Venus 诊断镜像本轮复测了启动和解码。

| 功能 | 实机验收范围 | 记录 |
| --- | --- | --- |
| 原生 UFS、8 GB 内存、显示/GPU | UFS 直启，1840×2944 画面与 GPU 加速，60/120/144 Hz，144 Hz 多层合成带宽修复 | [报告 52](docs/PORTING/52-2026-12-05-UFS-NATIVE-BOOT-FULL-HARDWARE.md)、[报告 59](docs/PORTING/59-2026-12-05-TIANMA-144HZ-DEVICE.md)、[报告 67](docs/PORTING/67-2026-12-06-DPU-144HZ-BW-AND-9MS-SENSORS.md) |
| 有线 USB、OTG、存储 | 冷启动有线 ADB、息屏防断连、U 盘 exFAT 自动挂载 | [报告 53](docs/PORTING/53-2026-12-05-WIRED-USB-AND-ADSP-QDSP6-BRINGUP.md)、[报告 62](docs/PORTING/62-2026-12-06-USB-SCREEN-OFF-DISCONNECT-FIX.md)、[报告 65](docs/PORTING/65-2026-12-06-USB-OTG-EXFAT-VOLD-AND-SLEEP-AUDIT.md) |
| 传感器、键盘、触控板、手写笔 | SLPI 41 项传感器、旋转、快速冷启、磁吸合盖开盖、POGO 输入和 AP500U | [报告 55](docs/PORTING/55-2026-12-05-POGO-MAGNETIC-KEYBOARD-TOUCHPAD.md)、[报告 57](docs/PORTING/57-2026-12-05-AUTOROTATE-41-SENSORS-AND-AP500U-STYLUS-VERIFIED.md)、[报告 64](docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-AND-CPUFREQ-VERIFIED.md)、[报告 67](docs/PORTING/67-2026-12-06-DPU-144HZ-BW-AND-9MS-SENSORS.md) |
| 四扬声器与板载主麦克风 | 四扬声器冷启动发声，WCD938x AMIC1 系统录音机实录，播放与录音可并行 | [报告 63](docs/PORTING/63-2026-12-06-FOUR-QS-SPEAKERS-COLDBOOT-VERIFIED.md)、[报告 66](docs/PORTING/66-2026-12-06-ONBOARD-MIC-AND-USB-AUDIO.md) |
| 蓝牙和 Type-C 耳机 | 用户实测蓝牙 A2DP 耳机播放与 Type-C 数字耳机音频通过 | [12 月 7 日外设交接](HANDOFF-2026-12-07-GOODIX-FINGERPRINT.md) |
| 双摄与录像播放 | 前摄 HI1339、后摄 S5K4H7、GT9772 自动对焦、Aperture 双摄预览、前摄人脸解锁、闪光灯/手电筒、1080p 录像和相册 1.0× 回放。已验收的录像编码器为 `c2.android.avc.encoder`，Venus 硬件编码缺少实机验收记录 | [报告 69](docs/PORTING/69-2026-12-07-DUAL-CAMERA-AND-REAR-AF.md)、[报告 70](docs/PORTING/70-2026-12-07-FLASH-LED-VIDEO-REC-AND-FLICKER-FIX.md) |
| 指纹与系统服务 | Goodix 指纹录入、模板持久化和解锁，QSEECOM / Gatekeeper、WebView、欢律定位 | [报告 71](docs/PORTING/71-2026-12-07-GOODIX-FINGERPRINT-AND-QSEECOM-GATEKEEPER.md)、[报告 72](docs/PORTING/72-2026-12-07-PD-PPS-FASTCHARGE-LOCATION-AND-CTN730.md)、[12 月 7 日外设交接](HANDOFF-2026-12-07-GOODIX-FINGERPRINT.md) |
| 电源与基础外设 | Wi-Fi、电量计、RTC、按键，CPU 动态调频与空闲，PPS 启泵、退出关泵与固定 PD 回退，拔线息屏和亮屏后回插 ADB | [12 月 5 日主线交接](HANDOFF-2026-12-05-ACK618-UFS.md)、[报告 64](docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-AND-CPUFREQ-VERIFIED.md)、[报告 72](docs/PORTING/72-2026-12-07-PD-PPS-FASTCHARGE-LOCATION-AND-CTN730.md)、[报告 74](docs/PORTING/74-2026-12-07-PPS-STOP-READBACK.md)、[报告 75](docs/PORTING/75-2026-12-07-S2IDLE-ENTRY-AUDIT.md) |

CTN730 物理充电、DP 外接显示、PPS 峰值功率与整机 `s2idle` 的验收边界见[报告 72](docs/PORTING/72-2026-12-07-PD-PPS-FASTCHARGE-LOCATION-AND-CTN730.md)、[报告 73](docs/PORTING/73-2026-12-07-TYPEC-DP-ALTMODE-PS5169.md)和[报告 75](docs/PORTING/75-2026-12-07-S2IDLE-ENTRY-AUDIT.md)。

## 镜像和构建入口

硬解必要数据已迁回旧构建机，接手目录为 `/hy-tmp/tb371fc-venus-handoff-20261208`。实测载荷、源码、探针和构建日志均可从此处取得。旧机已验证可重打包同内容的 vendor，完整 Soong 重编尚未复验。[云机迁移日志](docs/PORTING/83-2026-12-08-VENUS-CLOUD-MIGRATION.md)

- 本轮持久化只刷了 `super-dmaheap.img`，继续使用此前含媒体与相机模块的诊断 `boot_a`。本地产物位于 `artifacts/2026-12-08/venus-module-only-candidate/`，含 `vendor-dmaheap.raw`、刷写前 `boot_a` 回读、探针 JAR、`venus-95` 至 `venus-98` 实机日志及 ioctl 跟踪。完整镜像、分区回读和载荷保留在本地或构建机。
- 当前 vendor 由与刷写前实机哈希一致的 EROFS 基线重建，使用 [UFS 打包脚本](scripts/los23/native/pack-ack618-ufs-cloud.sh) 的 `--stage-venus-vendor VENDOR_TREE CODEC2_PAYLOAD`。完整打包通过 `ENABLE_C2_V4L2=1` 与 `C2_V4L2_PAYLOAD` 使用对应 Soong 服务及库。用 [super 生成器](scripts/los23/host/make_super_and_vbmeta.py) 复用与设备回读同哈希的 `system_a`。升级步骤和 EROFS 参数见报告 82。
- 已复核旧构建机具有 `/hy-tmp/ack-61865-planA/src/kernel_common`、`toolchain`、`out` 以及 `/hy-tmp/tb371fc-cloud-20261204/out/kernel`，可从中取内核 `Image` 与 Venus 模块。旧机也保留 `/hy-tmp/tb371fc-soong-23.0/matched` 的 Codec2 源码及构建目录。目录名沿用历史命名，实机使用原生 UFS 启动。
- 最近诊断使用云机的 `/root/ack618-venus-diag/src`、`repro-media` 和 `toolchain`。内核公共源码基线为 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`，工具链为 Clang r596125。读取设备得到的有效 [#15 配置](evidence/2026-12-07-goodix/kernel-15.config) SHA-256 为 `1fa269625aa626657f40572a24f8c120993609a615e3f5859ba939b7d06506ae`。诊断补丁依次叠加 [IOVA](patches/diagnostic/venus-dmabuf-iova-trace.patch)、[IOMMU domain](patches/diagnostic/venus-iommu-domain-trace.patch)、[DMA-BUF exporter](patches/diagnostic/venus-dmabuf-exporter-trace.patch)。云端三个媒体文件的[累计源码补丁](patches/diagnostic/venus-2026-12-08-media-source.patch)可直接应用到该内核基线。只替换九个媒体模块的历史候选有符号 CRC 不兼容记录。[报告 81](docs/PORTING/81-2026-12-08-VENUS-TRACE-MODULE-ABI-BLOCK.md)
- 最近 Codec2 实机版本使用 `/hy-tmp/tb371fc-soong-23.0/matched/external/v4l2_codec2`，输出在 `matched/out/venus-diagnostic`。构建入口为 [run-venus-ninja.sh](scripts/los23/native/run-venus-ninja.sh)，Android Clang r547379、JDK 21，目标 `lineage_arm64_bvN4`。组件库 SHA-256 为 `cc24b1ddddf02ce989b14f6925a2c5f8a1c3b66fcda35cf662c2a3dd818b90c9`。[Soong 源码和复现记录](docs/PORTING/77-2026-12-07-VENUS-SOONG-BRINGUP.md)

## 接手续查

同日的[内核运行时审计](docs/PORTING/85-2026-12-08-VENUS-RUNTIME-EFFICIENCY.md)记录了 1080p AVC 的偶发 STREAMON 失败、DMA 日志成本和会话独立的 CSD 补丁。补丁已通过宿主验证，尚未刷入。 [报告 87](docs/PORTING/87-2026-12-08-VENUS-STREAMING-LIFECYCLE.md)补录后续实机 `EIO`、4K 队列和会话清理补丁。 [12 月 9 日实机报告](docs/PORTING/89-2026-12-09-VENUS-RUNTIME0018-DEVICE.md)记录三模块候选已从 A 槽启动，1080p AVC 与 360p HEVC 通过，4K 仍有少帧。

1. 用同一 4K 样片和 [MediaCodec 探针](scripts/los23/host/VenusMediaCodecProbe.java) 的 `--default --elementary` 重现停滞，采集 CAPTURE `QBUF`、VB2 完成、`DQBUF` 和 Codec2 work ID。设备已暂存样片与 JAR，以下命令可在 `adb shell` 中执行。

   ```sh
   cd /data/local/tmp/tb371fc-venus-source-trace82
   CLASSPATH="$PWD/venus-persistent-probe.jar" app_process /system/bin \
       VenusMediaCodecProbe --default --elementary "$PWD/hevc-2160p.hevc" 3840 2160 240
   ```

2. 239 帧的失败轮在 drain 时遗留 bitstream ID 117（PTS 4 秒），成功轮能从 CAPTURE 取回该帧。成功轮中 CAPTURE 最少需 18 个，实际申请 25 个，并使用槽位 0–10。停滞轮映射过 23 个 CAPTURE 缓冲，现有数据不足以判断缓冲池是否耗尽。临时 ftrace 实例录到 0 个事件。下一次先确认跟踪能采到事件，再采集失败轮，结合 Surface 消费或 ByteBuffer 对照定位。
3. 修复后在实机重复验收 4K 240/240 + EOS，检查真实播放画面并复验 AVC 与较低分辨率 HEVC。保留当前镜像和回读哈希，刷机时核对 `spinel / a / unlocked: yes`，沿用原生 UFS 的 `boot_a`、`dtbo_a`、`super`。实测 bootloader 对临时 `fastboot boot` 返回 `unknown command`，`recovery_a` 保留为原厂救援入口。
