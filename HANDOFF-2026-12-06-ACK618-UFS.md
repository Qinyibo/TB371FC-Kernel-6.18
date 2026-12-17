# TB371FC ACK 6.18.65 + 原生 UFS Android 16 全栈交接文档（2026-12-06）

- **更新日期**：2026-12-06 20:46 CST（UTC+8）
- **当前分支**：`collab/ack618-usb-bugfix`
- **目标设备**：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`；`recovery_a` 永久保留原厂 TWRP 安全救援入口，禁止误覆盖）
- **运行架构**：ACK 6.18.65 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（LineageOS 23 / Android 16）+ `userdata` + `metadata`
- **唯一打包入口**：[scripts/los23/native/pack-ack618-ufs-cloud.sh](scripts/los23/native/pack-ack618-ufs-cloud.sh) + [scripts/los23/host/make_super_and_vbmeta.py](scripts/los23/host/make_super_and_vbmeta.py)

---

## 一、已通过实机验收（`DEVICE_VERIFIED`）全栈硬件清单

| 模块 | 状态 | 关键实现与验收报告 |
| --- | --- | --- |
| 原生 UFS 启动 + 8GB 全内存 + F2FS/FBE | `DEVICE_VERIFIED` | `tb371fc_hi_bad_window@1d3000000` `no-map`；[报告 46](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/46-2026-12-04-MEM8G-NOMAP-UNLOCK.md)、[报告 52](docs/PORTING/52-2026-12-05-UFS-NATIVE-BOOT-FULL-HARDWARE.md) |
| 显示 + Adreno 650 GPU + 60/120/144Hz（防拒帧） | `DEVICE_VERIFIED` | 1840×2944，Mesa Turnip / Open Composer / Gralloc5 + `0014` DPU `max_bw_high=24GB/s`（144Hz 多层合成零拒帧）；[报告 45](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/45-2026-12-04-PLANA-ACK618-FULL-PARITY.md)、[报告 59](docs/PORTING/59-2026-12-05-TIANMA-144HZ-DEVICE.md)、[报告 67](docs/PORTING/67-2026-12-06-DPU-144HZ-BW-AND-9MS-SENSORS.md) |
| Venus AVC / HEVC 硬件视频解码 | `DEVICE_VERIFIED` | AIDL `c2.v4l2.avc/hevc.decoder`（`/data/misc/tb371fc-c2-v4l2-service`）+ `0012` 补丁 + `fix4`，冷启四连测 60/60 + EOS；[报告 61](docs/PORTING/61-2026-12-06-VENUS-AVC-HEVC-PERSISTENT-VERIFIED.md) |
| ADSP/QDSP6 + 四扬声器（4× TFA9894 QS） | `DEVICE_VERIFIED` | 冷启动零干预 4/4 `CALIBRATION_OK` + `all four unmuted`，Android Audio HAL 原生发声；[报告 53](docs/PORTING/53-2026-12-05-WIRED-USB-AND-ADSP-QDSP6-BRINGUP.md)、[报告 63](docs/PORTING/63-2026-12-06-FOUR-QS-SPEAKERS-COLDBOOT-VERIFIED.md) |
| 板载麦克风录音（WCD938x `AMIC1`）+ USB-C 音频驱动 | `DEVICE_VERIFIED`（麦）/ `PARTIAL`（USB 音频模块） | `TX_CODEC_DMA_TX_3` + `wcd938x` SoundWire + `MultiMedia2` capture + 32 位 `audio.primary.kona.so`（全双工 880 Hz 闭环 DFT `+82.9 dB` SNR，冷启静默直录通过）；`snd-usb-audio.ko` 已随启动加载；[报告 66](docs/PORTING/66-2026-12-06-ONBOARD-MIC-AND-USB-AUDIO.md) |
| SLPI + 41 项传感器 9ms 原生快速冷启动 + 自动旋转 | `DEVICE_VERIFIED` | `0002` 可写 RAM `hexagonrpcd`（`/dev/sns_reg_rw`，`persist` 严格 `ro`）+ SwitchRoot 100ms 同步，零等待零软重启，开机 `StartNativeSensorService = 9ms` 直接 `41 running`；[报告 54](docs/PORTING/54-2026-12-05-SLPI-SENSORS-FULL-STACK.md)、[报告 64](docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-AND-CPUFREQ-VERIFIED.md)、[报告 67](docs/PORTING/67-2026-12-06-DPU-144HZ-BW-AND-9MS-SENSORS.md) |
| 磁吸键盘霍尔合盖息屏 / 开盖亮屏 | `DEVICE_VERIFIED` | `CONFIG_INPUT_UINPUT=y` + [tb371fc_hall_lid.c](tools/sensors/tb371fc_hall_lid.c)（`bu52053nvx` active-low `TB371FC_HALL_INVERT=1` -> `SW_LID`），实测合盖即息屏、开盖即亮屏；[报告 64](docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-AND-CPUFREQ-VERIFIED.md) |
| `cpufreq` + `cpuidle` 双解锁 + 电量计/充电/RTC | `DEVICE_VERIFIED` | `qcom-cpufreq-hw` + `schedutil` 3 集群（最高 2.84 GHz）+ `psci_idle`（`WFI` + `cpu-sleep-0-0`）+ `firmware_class.path=/vendor/firmware`；[报告 64](docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-AND-CPUFREQ-VERIFIED.md) |
| 有线 USB ADB + 息屏防断连 + USB OTG（exFAT/`vold`） | `DEVICE_VERIFIED` | `0013` DWC3 防休眠补丁；DWC3 ↔ `pm8150b` Type-C 双角色自动切换 + 5V VBUS + `CONFIG_EXFAT_FS=y` + `voldmanaged=usbotg:auto`，实测 U 盘即插即用；[报告 62](docs/PORTING/62-2026-12-06-USB-SCREEN-OFF-DISCONNECT-FIX.md)、[报告 65](docs/PORTING/65-2026-12-06-USB-OTG-EXFAT-VOLD-AND-SLEEP-AUDIT.md) |
| POGO 磁吸键盘/触控板 + AP500U 主动手写笔 + 实体按键 | `DEVICE_VERIFIED` | `17EF:6175` 键盘/触控板、AP500U 4096 级压感/倾角/悬停/双侧键（`0007` 补丁）；[报告 48](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/48-2026-12-04-HARDWARE-KEYS-AND-SPMI-IRQ-FIX.md)、[报告 55](docs/PORTING/55-2026-12-05-POGO-MAGNETIC-KEYBOARD-TOUCHPAD.md)、[报告 57](docs/PORTING/57-2026-12-05-AUTOROTATE-41-SENSORS-AND-AP500U-STYLUS-VERIFIED.md) |
| QCA6390 Wi-Fi + 蓝牙（btlinux + 音频 HAL 在线） | `DEVICE_VERIFIED` | Wi-Fi 冷启可用；蓝牙 `hci0`、`btlinux` 与 `bluetooth.audio-service-system` 均在线；[报告 45](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/45-2026-12-04-PLANA-ACK618-FULL-PARITY.md)、[报告 65](docs/PORTING/65-2026-12-06-USB-OTG-EXFAT-VOLD-AND-SLEEP-AUDIT.md) |
| 后台无效/崩溃服务清理 | `DEVICE_VERIFIED` | 移除 7 项高频崩溃/刷屏服务，运行态零持续崩溃；[报告 64](docs/PORTING/64-2026-12-06-SENSORS-COLDBOOT-HALL-LID-AND-CPUFREQ-VERIFIED.md) |

---

## 二、当前实机镜像（不入 Git）

- 本地目录：`artifacts/2026-12-06/ufs-mic-final/`
  - `boot_a.img`：`dd424d08b0c6c02e8ca41e8bdbb5e29f6f8cd9f58a99f7caabad412f63a962fd`（含 `0014` DPU 24GB/s + `fuse.ko` + SwitchRoot 100ms 同步）
  - `dtbo_a.img`：`45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
  - `vendor-ufs.raw`：`c85d77539daebf70312a06e59013c975c629b8d4e63fcb38ed00d9c038a8e49c`（含 `0002` `hexagonrpcd` + `b8ad8391...` 录音 HAL）
  - `super.img`：`83b69f5ef94b25522e41ad5c67d26f26613b7c29d90d5c9aa18cb357399b037d`
  - `audio.primary.kona.so`：`b8ad8391799a96d57ede2d7512f203e4e1df1cc0ce2dcf320e1d3cd1c2be5d81`
  - `hexagonrpcd`：`8f2d63d132588a69d63a66cc63bef047ab69dbd164de04a53375ab2ee40200d1`
- 协作用预编译用户态交付包（`4.8 MiB`，73 文件，含 `MANIFEST.txt` 与 `SHA256SUMS`）：
  - `artifacts/2026-12-06/tb371fc-collab-userspace-20261206.tar.gz`（SHA-256 `2a9456a1acdf8f98c9beb0869a7f1a81b85abc1113e05a7a5cbefb18d413bb71`）

---

## 三、后续实机记录

USB-C 数字耳机和蓝牙 A2DP 已由用户实测通过。前后摄、后摄对焦、闪光灯和相机录像及回放也已验收。当前各功能的验证范围和硬解续查入口见[12 月 8 日交接](HANDOFF-2026-12-08-VENUS-DMAHEAP.md)。
