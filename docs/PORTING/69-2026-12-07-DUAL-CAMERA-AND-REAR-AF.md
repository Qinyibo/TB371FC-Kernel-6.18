# 69. 原生双摄（后摄 S5K4H7 + GT9772 自动对焦 + 前摄 HI1339）冷启动持久化实机验收

- **测试日期（北京时间）**：2026-12-07 08:23 ~ 08:36 CST
- **目标设备**：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **验证状态**：`DEVICE_VERIFIED`（双摄硬件绑定、后摄 GT9772 自动对焦锁焦、前摄 HI1339 4208×3120 RAW10 开流、Aperture 前后摄预览及全线基线零回归均通过冷启动实机验收）
- **协作资料同步来源**：`origin/collab/camera-reproduction-20261206@ef97d2f`（检出 `tools/camera/`）
- **内核版本**：`6.18.65-tb371fc-android16-firststage+ #14 SMP PREEMPT Sun Dec 6 20:34:09 CST 2026`

## 1. 集成内容

1. **后摄 GT9772 VCM 自动对焦**：
   - 新增静态 DT 驱动 [tb371fc_gt9772_static.c](../../tools/camera/rear-focus/stock-ldoc7/tb371fc_gt9772_static.c)（编译为 `tb371fc_gt9772.ko`，SHA-256 `41a193117024e7b0dc8127de84f242dec03218b27f93ebdac4c346fec90b4f3c`）；
   - 严格遵循 PMIC C 电源约束：在 `/soc@0/rsc@18200000/regulators-1`（`qcom,pm8150l-rpmh-regulators`, `qcom,pmic-id = "c"`）增加 `vdd-l7-l11-supply = <&bob>` 与 `ldo7`（`tb371fc_rear_vaf`, `2800000 uV`），在 `cci@ac4f000/i2c-bus@0` 下挂 `focus@c`（`compatible = "lenovo,tb371fc-gt9772"`）；
   - 规避空闲开机读 CCI0 超时：`probe` 仅设置 2.800 V 约束并注册 `tb371fc-rear-gt9772` V4L2 subdev（`V4L2_CID_FOCUS_ABSOLUTE` 140..820），上电与初始化序列（`0xed:0xab, 06:88, 07:01, 08:28, set_dac(350)`）在 `motor_open()` 后摄开流时执行。
2. **前摄 HI1339（4208×3120 RAW10）**：
   - 使用 [hi1339-raw.c](../../tools/camera/kernel/hi1339/hi1339-raw.c) 编译 `hi1339_raw.ko`（SHA-256 `d825f0f5b4063c4f6a23333d0d931aadbff5b76dab0704a590a42779eced8e47`）；
   - 在 `board-ufs.dtb` 启用独立 `cci@ac50000`（CCI1），在 PMIC C `regulators-1` 新增 `ldo2`（`1104000 uV`，精确 8 mV selector）与 `ldo4`（`2800000 uV`），共享 `ldo5`（`1800000 uV`），新增 `gpio92`/`gpio95` pinctrl，并在 `cci@ac50000/i2c-bus@0` 挂 `camera@20`（`lenovo,tb371fc-hi1339-raw`）连接 `camss@ac6a000/ports/port@1/endpoint`（`CSIPHY1 -> CSID1 -> VFE1`）。
3. **持久化打包与双摄切换**：
   - 更新 [pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)，在 `/vendor/lib/modules/` 集成 `s5k4h7.ko`、`tb371fc_gt9772.ko`、`hi1339_raw.ko`，在 `init.tb371fc.camera.rc` 的 `on early-boot` 自动加载并固化 `debug.tb371fc.camera.rgb_preview=1`、`ro.hardware.camera=qcom` 与 `LD_PRELOAD=/vendor/lib64/hw/camera.qcom.so`；
   - 恢复 `/vendor/etc/permissions/android.hardware.camera.front.xml`，Aperture 完整支持前后双摄切换。

## 2. 产物清单（2026-12-07）

| 产物 | 大小 | SHA-256 |
| --- | --- | --- |
| `tb371fc_gt9772.ko` | 418,768 B | `41a193117024e7b0dc8127de84f242dec03218b27f93ebdac4c346fec90b4f3c` |
| `hi1339_raw.ko` | 461,408 B | `d825f0f5b4063c4f6a23333d0d931aadbff5b76dab0704a590a42779eced8e47` |
| `board-ufs-dualcam.dtb` | 124,000+ B | `91179f2f4af0a3fc3a050b33fd169763e87daba97cfa49577d153bfc0bd19ca7` |
| `boot_a.img` | 78,749,696 B | `9376658c885a9bc742ef6513f369de87e94ee9696018a367866f2d1a87443d3d` |
| `vendor-ufs.raw` | 516,673,536 B | `f20098fc7a0c367069b05a18444ad1ca3154a6ad3b05a604a2269e98019b0171` |
| `super.img` | 3,202,867,852 B | `fd51cf8aa1bd294f8ad5ac1e555b3ad0e14b952ad885949de1bd38c56c82df1b` |

## 3. 冷启动实机验收证据（2026-12-07 08:34 CST，无人工干预）

刷入 `boot_a` + `super`（未触碰 `recovery_a`）后冷启动实测：

```text
[    0.211766] tb371fc_rear_vaf: Setting 2800000-2800000uV
[   14.541045] tb371fc-rear-gt9772 20-000c: GT9772 V4L2 focus node registered (static DT, VAF=2.800V)
[   49.228403] tb371fc-rear-gt9772 20-000c: GT9772 opened (startup=0 -> 350)

ro.hardware.camera=qcom
debug.tb371fc.camera.rgb_preview=1
PROVIDER_PID=767, LD_PRELOAD=/vendor/lib64/hw/camera.qcom.so
SF_BEFORE=836 -> SF_AFTER=836 (0 crashes)

dumpsys media.camera:
  Number of camera devices: 2 (ADD device 0 BACK, ADD device 1 FRONT)
  Camera 0 (BACK): afAvailableModes = [0 1 4 3] (OFF / AUTO / CONTINUOUS_PICTURE / CONTINUOUS_VIDEO)
  Camera 1 (FRONT): afAvailableModes = [0]

后摄实测（Aperture Camera ID 0）:
  TB371FC_GT9772 lens ready /dev/v4l-subdev0 (140..820)
  Camera 0 streaming active (3264x2448 stride=4080)
  TB371FC_CAMERA_REAL_PREVIEW 1600x1200
  TB371FC_GT9772 AF start dac=350 trigger=1 video=0
  TB371FC_GT9772 AF best=350 peak=6269.872 low=3967.036 confident=1 confirm=5040.365 ms=233 moves=3

前摄实测（Aperture Camera ID 1）:
  Opened camera 1 (hi1339)
  Camera 1 streaming active (4208x3120 stride=5264)
  Active Camera Clients: (Camera ID: 1, org.lineageos.aperture), Frames produced: 50
  TB371FC_CROS_IMPORT tried=16 accepted=16 rejected=0
  TB371FC_FRAME_COUNTS preview=511 jpeg=0 buffer_errors=0

全线基线零回归:
  DPU_BW_ERR: 0
  StartNativeSensorService took to complete: 6ms
  AUDIO_CARD: 0 [TB371FCFirstTFA]
  FUSE_STORAGE: 3
```

## 4. 人脸解锁（SenseProvider + 前摄 HI1339）实机验收（2026-12-07 08:43 CST）

- **验证状态**：`DEVICE_VERIFIED`
- **链路**：LineageOS 23 内置 `co.aospa.sense`（`SenseProvider` / `sensorId: 1008` + `libmegface.so`）直接调用前摄 HI1339（Camera ID 1）完成人脸录入与锁屏解锁。
- **脱敏实测统计（`dumpsys face`）**：
  ```text
  sensorId: 1008, provider: SenseProvider
  enrolled count: 1, HAL deaths since last reboot: 0
  Accept Count: 3, Average Latency: 776 ms (611 ms / 772 ms / 947 ms)
  ```
