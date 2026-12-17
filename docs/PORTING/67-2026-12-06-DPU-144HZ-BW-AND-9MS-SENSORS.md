# 67. 144Hz DPU 带宽拒帧修复 + 9ms 原生快速冷启动传感器 + 上游相机源码同步

- 日期：2026-12-06（CST）
- 验证层级：
  - 144Hz DPU 带宽上限修复（`0014`）：`DEVICE_VERIFIED`
  - 9ms 原生快速冷启动传感器（`0002` 可写 RAM `hexagonrpcd` + SwitchRoot 100ms 同步 + 移除 72s 软重启）：`DEVICE_VERIFIED`
  - 上游相机文档与工具/校色源码同步（`tools/camera/`）：`BUILD_ONLY` / 源码同步就绪（尚未在 `device-01` 上启用 CAMCC/CCI/传感器 DTB，待按安全分阶段流程先探测本机物理后摄芯片批次后点亮）
- 目标设备：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- 脱敏原始证据：[2026-12-06-dpu-144hz-bw-and-9ms-sensors-verified.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-06-dpu-144hz-bw-and-9ms-sensors-verified.txt)

## 一、核心改动与根因修复

1. **144Hz DPU 多层合成带宽拒帧卡顿修复（[0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/tb371fc/0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch)）**：
   - 根因：2944×1840@144Hz 下录音机停止弹窗/多层动画叠加时，DPU 计算瞬时带宽 `16,686,121 kB/s` 仅超出 `sm8250_perf_data.max_bw_high = 16,600,000 kB/s` 约 0.5%，导致 `dpu_core_perf_crtc_check` 返回 `-E2BIG (-7)` 触发 SurfaceFlinger 拒帧卡住。
   - 修复：将 `drivers/gpu/drm/msm/disp/dpu1/catalog/dpu_6_0_sm8250.h` 中 `.max_bw_high` 提升至 `24,000,000 kB/s`（仍在 SM8250 LPDDR5 带宽能力内），增量重编 `Image`（SHA-256 `aef6bfde...`，零 ABI 变化）。
2. **同步上游 `7bc67bc` / `2c2e007` 原生快速冷启动传感器（`StartNativeSensorService = 9ms`）**：
   - 检出 [0002-hexagonrpcd-support-fast-rw-persist-registry.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/sensors/0002-hexagonrpcd-support-fast-rw-persist-registry.patch) 与 [build-hexagonrpcd.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/sensors/build-hexagonrpcd.sh) / [apply-fast-coldboot-offline.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/sensors/apply-fast-coldboot-offline.sh) / [verify-unified-full.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/sensors/verify-unified-full.sh)，在云端重编支持内存可写注册表的静态 arm64 `hexagonrpcd`（SHA-256 `8f2d63d1...`）。
   - 更新 [pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)：SwitchRoot 前 100ms 步进等待 ADSP/SLPI 进入 `running`；`init.tb371fc.adsp.rc` 在 `on fs` 只读挂载 `/mnt/vendor/persist` 并拷贝 `sensors/registry/` 至纯内存 `tmpfs` `/dev/sns_reg_rw/`；`mkfs.erofs -T 1230768000` 对齐时间戳；**彻底移除 72s 软重启绕过脚本 `tb371fc-sensors-coldboot.sh`**。
3. **同步上游相机源码与安全分阶段文档**：
   - 同步 `origin/collab/tb371fc-sync-20261206@7bc67bc` 的 `tools/camera/`（含 `stage-tb371fc-camcc-dtb.py`、`stage-s5k4h7-rear-id.py`、`stage-tb371fc-rear-camss-dtb.py`、`tb371fc-rear-raw-probe.c`、`hi1339-rawcal/`、`s5k4h7-rawcal/`）及 [TB371FC-NATIVE-CAMERA-BRINGUP.md](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/docs/PORTING/TB371FC-NATIVE-CAMERA-BRINGUP.md)、[CAMERA-DIRECT-BOOT-CHECKPOINTS.md](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/docs/CAMERA-DIRECT-BOOT-CHECKPOINTS.md)。
   - 说明：由于同机型存在 OFILM S5K4H7 与 QTECH GC08A3 两种后摄批次且当前仓库尚不含 `s5k4h7` 外部驱动与 `camera.qcom.so` 完整 `ABI_ROOT` 依赖，本轮暂未在 `device-01` DTB 中盲目启用 CAMCC/CCI/传感器，留待下一专项按“CAMCC 电源域 → CCI0 ID 探针 → CAMSS RAW10 → Camera HAL”安全顺序逐级点亮。

## 二、冷启动零干预终验结果

- `boot_a.img` SHA-256：`dd424d08b0c6c02e8ca41e8bdbb5e29f6f8cd9f58a99f7caabad412f63a962fd`
- `vendor-ufs.raw` SHA-256：`c85d77539daebf70312a06e59013c975c629b8d4e63fcb38ed00d9c038a8e49c`
- `super.img` SHA-256：`83b69f5ef94b25522e41ad5c67d26f26613b7c29d90d5c9aa18cb357399b037d`
- 实机冷启动 30.52s 首次进入系统即完成：
  - `StartNativeSensorService took to complete: 9ms`（零等待、零软重启）；
  - `Total 41 h/w sensors, 41 running 0 disabled`（总计 52 项），`bu52053nvx` 霍尔（`connections=1`）与 `tb371fc-hall-lid` 在线；
  - `/dev/sns_reg_rw/registry` 281 文件在内存读写，`/mnt/vendor/persist` 严格 `ro` 挂载；
  - `DPU exceeds_bw count: 0`；
  - FUSE 内部存储 `emulated;0 mounted`、四扬声器 + `AMIC1` 录音 HAL（`b8ad8391...`）、`snd_usb_audio`、`schedutil`、`exfat` 全线零回归。
