# 70. 闪光灯/手电筒（PM8150L）、相机录像编码器修复与相机闪烁根因验收

- **测试日期（北京时间）**：2026-12-07 08:45 ~ 09:13 CST
- **目标设备**：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **验证状态**：
  - PM8150L 物理闪光灯/手电筒（`/sys/class/leds/white:flash`）：`DEVICE_VERIFIED`（冷启动自动加载、权限就绪、物理亮灭实测通过）
  - 相机闪烁与全面屏手势失效根因定位及 120Hz 零闪烁验证：`DEVICE_VERIFIED`
  - 相机录像（含停止录制不卡顿）与相册 MP4 视频播放（清晰 1.0x 速率、零色斑、零软重启）：`DEVICE_VERIFIED`（用户实机验收通过）
- **内核版本**：`6.18.65-tb371fc-android16-firststage+ #14 SMP PREEMPT Sun Dec 6 20:34:09 CST 2026`

## 1. 相机黑屏闪烁 + 全面屏手势失效根因与修复

- **实机抓证（`dmesg` + `DisplayModeDirector` + `RefreshRateSelector`）**：
  - Aperture 打开时向 `DisplayModeDirector` 投出 `PRIORITY_APP_REQUEST_RENDER_FRAME_RATE_RANGE = [60.0, 60.0]`；
  - 在 **144 Hz** 模式下，因 144 Hz 不是 60 Hz 整倍数，`DisplayModeDirector` 与 `SurfaceFlinger` 的 2 秒 `idle/touch_timer` 会在 **144 Hz ↔ 120 Hz** 之间反复切换；
  - 每次切频触发完整 DRM modeset（关屏黑屏 ~0.6s + `nvt_panel_disabling` 断触控 + `nvt_panel_resume_work` 重载 245 KB Novatek 固件 ~0.3s），直接导致画面不断黑屏闪烁及全面屏手势失效。
- **修复与实测**：
  - 实测在 **120 Hz**（`2 × 60 Hz`）下打开 Aperture 5 秒：`ZERO_MODESETS_AT_120HZ_OK`（0 次切频、0 次黑屏、0 次触控重载，全面屏手势正常）；
  - 在 `/vendor/build.prop` 持久化关闭自动切频定时器：
    - `ro.surface_flinger.use_content_detection_for_refresh_rate=false`
    - `ro.surface_flinger.set_idle_timer_ms=0`
    - `ro.surface_flinger.set_touch_timer_ms=0`
    - `ro.surface_flinger.set_display_power_timer_ms=0`

## 2. 相机录像编码器修复

- 排查发现 `/vendor/etc/media_codecs_c2.xml`、`media_codecs.xml`、`media_codecs_kona.xml`、`media_codecs_kona_vendor.xml` 仍声明了无法在主线 6.18 内核上运行的闭源 `c2.qti.*.encoder` 和 `OMX.qcom.video.encoder.*`，会导致系统优先选中失效硬编。
- 已在 [pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh) 中自动清理上述闭源编码器声明，冷启动实测两份 XML 残留数均为 `0`，让 Aperture 录像自动走 `c2.android.avc.encoder`。

## 3. 物理闪光灯 / 手电筒（PM8150L `led-controller@d300`）

- 从原厂 DTBO entry[2] 核对物理参数：`qcom,camera-flash0` 使用 `PM8150L`（USID 5）`led-controller@d300` 单通道 `flash_0`（`led-sources = <1>`，手电筒 `300 mA`、闪光 `1000 mA`、超时 `1280 ms`）。
- 关键修复：`qcom-spmi-pmic` 驱动对 2-USID PMIC（`PM8150L`）要求 `pmic@5` 必须存在兄弟主节点 `pmic@4`（否则 `0-05` 报 `-ENODATA`）；补齐 `pmic@4` + `pmic@5/led-controller@d300` 后一次注册成功。
- 树外编译 `led-class-flash.ko`（`b1507945...`）与 `leds-qcom-flash.ko`（`e35d3ee5...`），并恢复 [tb371fc_camera_provider_rear_color.cpp](../../tools/camera/s5k4h7-rawcal/tb371fc_camera_provider_rear_color.cpp) 中 `find_flash_led_brightness_path()` 扫描 `/sys/class/leds/white:flash/brightness`（重编 `camera.qcom.so`，SHA-256 `5bcddde8...`），在 `init.tb371fc.camera.rc` 中赋权 `cameraserver:camera 0664`。

## 4. 产物清单与冷启动实机证据（2026-12-07 09:12 CST）

| 产物 | SHA-256 |
| --- | --- |
| `led-class-flash.ko` | `b1507945ab39170612dfbdb1c7f148486132525e66e27dc995e54b70927dc556` |
| `leds-qcom-flash.ko` | `e35d3ee5f4131c02e8825cbfad8cd6e4109365632a64e0a649f948ec72cd0434` |
| `camera.qcom.so` | `5bcddde803ba855a927e72216e202653476508a3b1991c86d29dbf208c386853` |
| `boot_a_v2.img` | `b55ec5cdb77878398e1e72a4f9d3206a39971e3fe0df082409d2a6efc15e058a` |
| `vendor-ufs.raw` | `e222f8348998367551f75d8d928cb8091e6cab269ea8ec9035ac6e0c3a354648` |
| `super.img` | `ddf24981ee5a1534a8c45cb7898f17539193e9f1a17ff24ea10a57472235d602` |

```text
white:flash -> ../../devices/platform/soc@0/c440000.spmi/spmi-0/0-05/c440000.spmi:pmic@5:led-controller@d300/leds/white:flash
LED=/sys/class/leds/white:flash max=255 cur=0
-rw-rw-r-- 1 cameraserver camera /sys/class/leds/white:flash/brightness
on=60 -> off=0
Number of camera devices: 2 (Has a flash unit: true)
/vendor/etc/media_codecs_c2.xml QTI/OMX encoder count: 0
ro.surface_flinger.use_content_detection_for_refresh_rate=false, set_idle_timer_ms=0, set_touch_timer_ms=0
```

## 5. 录像卡死与相册播放软重启终极修复（2026-12-07 09:30 CST）

- **根因定位**：
  1. 录像 `GraphicBufferSource` 此前路由到了残留的 32 位 `android.hardware.media.omx@1.0-service` 与 4.19 闭源 `vendor.qti.hardware.display.allocator-service`（`qdgralloc` 去开已废弃的 `/dev/ion` 返回 `Out of memory -12`，导致编码器 0 帧输入卡死）；
  2. 清理并切至 64 位 `media.swcodec` 后，Aperture 成功录出 7.5 MB 1080p MP4（`2026-01-08-21-07-41-271.mp4`），但旧 `android.hardware.graphics.mapper@4.0-impl-qti-display.so` 拦截了相册播放 `format:35 (YUV420)` 时的 `IMapper` 查询，导致 `SurfaceFlinger` `SIGABRT`（`tombstone_28`）。
- **修复固化**：
  - 在 [pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh) 中彻底移除 4.19 闭源 `qdgralloc`（`allocator`/`mapper`）及 32 位 `omx@1.0-service`，同步从 `/vendor/etc/vintf/manifest.xml` 移除 `android.hardware.media.omx` 声明（避免 `mediaserver` 启动时永久阻塞等待 `IOmxStore/default`），并在 `/vendor/build.prop` 固化 `debug.stagefright.c2inputsurface=-1`；
  - 针对视频播放 `1920×1088 format:35 (YUV420)` 时 Mesa 退化为 `fallback gralloc` 导致 `SurfaceFlinger` `GaneshBackendTexture` `SIGABRT`（`tombstone_29`）的根本原因，编写并编译了 59 KB 自研 `CrOS Gralloc0 perform()` 桥接库 [tb371fc_gralloc_cros_shim.c](../../tools/graphics/gralloc-cros-shim/tb371fc_gralloc_cros_shim.c)（`gralloc.kona.cros-shim.so`，SHA-256 `074e58ed94d73a7917767958585452dc3d5c682a1dfc2a4760b1fc09aa3c73dd`），替换 `/vendor/lib64/hw/gralloc.kona.so`，让 Mesa 原生 `u_gralloc_cros_api` 直接读取 `minigbm` `cros_gralloc_handle` 的多平面 `fds`/`strides`/`offsets`/`modifier`；
  - 针对实验性 Venus V4L2 硬解 `c2.v4l2.avc.decoder` 在播放 H.264 时持续报 `VIDIOC_QBUF failed` / 丢帧导致杂乱色斑与进度条乱跳的问题（拉取实机录制的 MP4 在宿主机抽帧核对，码流画质本身完全清晰无色斑），在 [pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh) 中增加 `ENABLE_C2_V4L2=0` 默认开关并一并移除 4.19 闭源 `vendor.qti.media.c2@1.0-service.rc` / `c2_manifest_vendor.xml`，同时在 `/vendor/build.prop` 固化 `media.c2.hal.selection=aidl`、`debug.stagefright.ccodec=4`、`debug.stagefright.c2inputsurface=-1`，将编解码统一路由至 64 位 `media.swcodec`（`c2.android.*`）+ `CrOS Gralloc0` 通道；
  - 新版 `vendor-ufs-final.raw`（`aa79ff79e237c133a4f91cf05d20963affdf19025097d307353b56c0ea6e1863`）与 `super-final.img`（`3c9605f31ed786a4d478a86311c70943aa8744ba1cef68704f5c2e1acfadcb93`）已刷入冷启动验证通过：`boot_completed=1`、`media.swcodec` 成为唯一 Codec2 服务、`MESA : Using gralloc0 CrOS API`、`qdgralloc_count=0`、双摄与 `white:flash` 就绪；
  - 同步修复 `tools/audio/qs/qs_pcm.c` 中 `b[n - 1] == n` 换行符转义笔误（应为 `'\n'`）并在 `tools/audio/qs/qs_audio_hw.c` 移除 `out_get_latency` 日志刷屏（35,407 条 -> 0）及补充失败兜底节流，重编 32 位 `audio.primary.kona.so`（`286ddb0b3b7c960e5bfd8677f41140b7032f97d7334a2ec863e88b05309721b7`）打入 `vendor-ufs-audiofix.raw`（`4f7c05b62ed9252861acb04c3f0cf8841c28ccd12894aac4dc8bb6723aef62c5`），冷启动实测录像、停止录制及相册视频 1.0x 播放全部通过。
