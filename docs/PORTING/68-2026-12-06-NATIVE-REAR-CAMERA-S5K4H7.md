# 68. 原生后摄（OFILM S5K4H7 + CAMSS + 64-bit Camera HAL）实机点亮与冷启动持久化验收

- **测试日期（北京时间）**：2026-12-06 21:05 ~ 21:34 CST
- **目标设备**：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **验证状态**：`DEVICE_VERIFIED`（后摄 RAW10 采集、Android Camera HAL 注册、LineageOS 原生 Aperture 冷启动实时预览及全线基线零回归均通过实机冷启动验收；前摄 HI1339 与自动对焦/闪光灯留待后续阶段）
- **内核版本**：`6.18.65-tb371fc-android16-firststage+ #14 SMP PREEMPT Sun Dec 6 20:34:09 CST 2026`
- **基线提交**：`3164acbbc6e3d3eb92fe1a5d63f9e7d9e9746553`（`collab/ack618-usb-bugfix`）

## 1. 硬件分级安全探测（零启动风险）

1. 先打包仅启用后摄 DTB（CAMCC + CCI0 + S5K4H7 + CAMSS）、开机不自动加载相机模块的探测版 `boot_a.img`（SHA-256 `001917b3ac8e819ed39ab132c88998b2d8ff4c5544cdeaed58ff52758fa449c8`）单刷验证系统正常冷启动。
2. 进系统后通过 ADB 逐级手动 `insmod`：
   - `camcc-sm8250.ko`：加载正常，无 CAMCC 电源域卡死；
   - `i2c-qcom-cci.ko`：绑定 `ac4f000.cci`（CCI0）；
   - `s5k4h7.ko`（源码来自 `oproskyrin/TB371FC-6.12`）：成功绑定 `20-0010`（读出物理芯片 ID `0x487b`），确认为 **OFILM S5K4H7** 后摄模组；
   - `qcom-camss.ko`：成功注册 `/dev/media0`、`/dev/v4l-subdev0..24`、`/dev/video1..14`。
3. 运行 `tb371fc-rear-raw-probe /dev/media0 msm_vfe0_video0` 实拍真实 RAW10 帧：
   ```text
   route s5k4h7 20-0010:0 -> msm_csiphy0:0
   route msm_csiphy0:1 -> msm_csid0:0
   route msm_csid0:1 -> msm_vfe0_rdi0:0
   route msm_vfe0_rdi0:1 -> msm_vfe0_video0:0
   frame 0 bytes=9987840
   frame 1 bytes=9987840
   frame 2 bytes=9987840
   REAR_3_RAW10_FRAMES_OK 3264x2448
   ```

## 2. 64 位 Android Camera HAL 编译与接入

- **源码**：`tools/camera/s5k4h7-rawcal/tb371fc_camera_provider_rear_color.cpp` + `tools/camera/hi1339-rawcal/{cros_linear_bridge.cpp,selective_import_init.cpp}`；
- **头文件依赖**：`Lw5959/xiaomi-elish-linux-6.18`（`elish618_gralloc.h`、`include/hardware_camera3.h`）、云端 `minigbm/cros_gralloc/cros_gralloc_handle.h`、LineageOS `NdkCameraMetadataTags.h`；
- **云端编译环境**：`/usr/lib/llvm-21/bin/clang++` + `mesa-aospless` Android 16 aarch64 sysroot + 设备 `/apex/com.android.vndk.v34/lib64/libcamera_metadata.so`；
- **产物**：`camera.qcom.so`（426 KB，SHA-256 `c60a83e15598326c3e95cd81a73c6cea0aece8c1d885fccea1f98123aba8d225`）。
- **关键修复**：
  1. 因内核 `androidboot.hardware=tb371fc`，`hw_get_module("camera")` 默认无法命中 `camera.qcom.so`，在 `/vendor/build.prop` 追加 `ro.hardware.camera=qcom` 后 `vendor.camera-provider-2-4` 与 `cameraserver` 正常注册 `Camera ID: 0 (BACK)`；
  2. 为 `/vendor/etc/init/android.hardware.camera.provider@2.4-service_64.rc` 的 `vendor.camera-provider-2-4` 服务注入 `setenv LD_PRELOAD /vendor/lib64/hw/camera.qcom.so`，使 `selective_import_init.cpp` 劫持 `HandleImporter::importBuffer` 接管 `minigbm` 的 `cros_gralloc_handle`（`TB371FC_IMPORT_CLONED planes=2`），彻底消除旧 `qdgralloc` 拒收 `Invalid gralloc handle: ints(33/23) fds(3/2)` 导致的黑屏问题，实机输出 `TB371FC_CAMERA_REAL_PREVIEW 1600x1200`；
  3. 实机解锁打开 Aperture 时发现 `SurfaceFlinger` 的 `GaneshBackendTexture` 导入 `HAL_PIXEL_FORMAT_IMPLEMENTATION_DEFINED (format:34)` 2-plane YUV 纹理会触发 `SIGABRT` 导致软重启；启用 `camera.qcom.so` 内置属性 `debug.tb371fc.camera.rgb_preview=1`（将预览流切为 1-plane `RGBX_8888 / XB24` 线性纹理）后，`SurfaceFlinger` 零崩溃，实机确认后摄实时彩色画面清晰正常（`preview=9396, buffer_errors=0`，用户肉眼验收通过），且已同步写入 [pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh) 的 `/vendor/build.prop` 与 `init.tb371fc.camera.rc`；
  4. 当前尚未点亮前摄 HI1339，移除 `/vendor/etc/permissions/android.hardware.camera.front.xml` 后，彻底消除 CameraX `CameraValidator` 启动时 4 秒缺失前摄校验超时，Aperture 冷启动降至 `411ms` 秒出真实预览。

## 3. 持久化打包与产物清单

更新 `scripts/los23/native/pack-ack618-ufs-cloud.sh`：
- 默认启用 `ENABLE_REAR_CAMERA=1`；
- 将 `camcc-sm8250.ko`、`i2c-qcom-cci.ko`、`qcom-camss.ko`、`v4l2-cci.ko` 及其 V4L2/VB2 依赖加入 `adsp-mods`（并同 `s5k4h7.ko` 固化进冷启动 ramdisk / vendor）；
- 在 `vendor-ufs.raw` 集成 `/vendor/lib64/hw/camera.qcom.so`、`/vendor/lib/modules/s5k4h7.ko`、`/vendor/etc/init/init.tb371fc.camera.rc` 及 `ro.hardware.camera=qcom`。

| 产物 | 大小 | SHA-256 | 说明 |
| --- | --- | --- | --- |
| `camera.qcom.so` | 435,728 B | `c60a83e15598326c3e95cd81a73c6cea0aece8c1d885fccea1f98123aba8d225` | 64-bit 后摄 Camera HAL |
| `boot_a.img` | 78,749,696 B | `21abc3a183a2411376f46e71f51e51c5717be3d96b02953f4522b5c00a477967` | 含后摄 DTB + 全套相机 `.ko`（含 `s5k4h7.ko`） |
| `vendor-ufs.raw` | 516,214,784 B | `abdaa4a93c25df62491b1806fe0b6fa3e7b674a1527a4a7dfea47a89d0d2bfe7` | 含 `LD_PRELOAD` 修复，经 524 KB 4KB 块差量精确还原 |
| `super.img` | 3,202,409,100 B | `ba6fe273517fa5dc38d0caae92ba1c51c47e0cb92e0ececc57d5bd409bbc1271` | 稀疏 `super.img`（`system_a` + `vendor_a`） |

## 4. 实机冷启动验收证据（2026-12-06 21:33 CST，无人工干预）

刷入 `boot_a` + `super`（未触碰 `recovery_a`）后冷启动实测：
```text
Linux localhost 6.18.65-tb371fc-android16-firststage+ #14 SMP PREEMPT Sun Dec  6 20:34:09 CST 2026 aarch64 Toybox
Mem: 7520 MiB
ro.hardware.camera=qcom
provider=running cameraserver=running
/dev/media0 (system:camera 0660)
/sys/bus/i2c/drivers/s5k4h7/20-0010 -> ../../../../devices/platform/soc@0/ac4f000.cci/i2c-20/20-0010
Number of camera devices: 1
ADD device 0, reason: (Device added)

Starting: Intent { cmp=org.lineageos.aperture/.CameraLauncher }
LaunchState: COLD, TotalTime: 411ms
PROVIDER_PID=773, LD_PRELOAD=/vendor/lib64/hw/camera.qcom.so
tb371fc_camera: Opened camera 0 (s5k4h7)
tb371fc_camera: TB371FC_IMPORT_CLONED planes=2 (0 qdgralloc errors)
tb371fc_camera: Camera 0 streaming active (3264x2448 stride=4080)
tb371fc_camera: TB371FC_CAMERA_REAL_PREVIEW 1600x1200

DPU_BW_ERR: 0
StartNativeSensorService took to complete: 10ms
AUDIO_CARD: 0 [TB371FCFirstTFA]
FUSE_STORAGE: 3
```

## 5. 后续计划

1. 推进前摄（HI1339 on CCI1 / CSIPHY1）驱动移植与双摄切换（届时恢复 `android.hardware.camera.front.xml`）；
2. 验证后摄拍照 JPEG 落盘与自动对焦/曝光微调；
3. 验证物理 USB-C 耳机即插即用（`snd-usb-audio.ko` 已随冷启动自动加载）。
