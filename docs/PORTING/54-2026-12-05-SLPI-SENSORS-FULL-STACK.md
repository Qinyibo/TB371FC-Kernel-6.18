# 54 · SLPI + 主线 FastRPC (`hexagonrpcd`) + 全套 41 项传感器实机验收

- **日期**：2026-12-05 18:30–18:43 CST（UTC+8）
- **设备**：`device01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **内核**：`6.18.65-tb371fc-android16-firststage+ #7 SMP PREEMPT Sat Dec 5 11:07:46 CST 2026 aarch64`（无需修改内核源码或重编内核）
- **基线提交**：`4f3d590a0df7342dfd91849c466cf51f0ceb0a29`（`collab/ack618-usb-bugfix`）
- **新增补丁**：[0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/sensors/0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch)
- **打包脚本**：[pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)
- **脱敏原始证据**：[2026-12-05-slpi-sensors-41-verify.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-05-slpi-sensors-41-verify.txt)

---

## 一、实机验收结果汇总

| 验证项目 | 验证等级 | 关键实机证据 |
| --- | --- | --- |
| SLPI PAS 远端处理器冷启动 | `DEVICE_VERIFIED` | `remoteproc0` (`name=slpi`, `firmware=qcom/sm8250/slpi.mdt`) 在 `3.114s -> 3.274s`（`0.160s`）启动并进入 `state=running`，同时 `remoteproc1` (`adsp`) 同步 `running` |
| 主线 `fastrpc.ko` + `qrtr-smd.ko` | `DEVICE_VERIFIED` | `/dev/fastrpc-sdsp` (10,259) 与 `/dev/fastrpc-adsp` (10,260) 就绪，SLPI Node 9 QRTR `Service 400 (SNS_CLIENT_SVC)`、`Service 66 (SERVREG_NOTIF)` 全部上线 |
| 主线 FastRPC `hexagonrpcd` 接入 `sensorspd` | `DEVICE_VERIFIED` | 修复 `rpcd_builder.c` 映射完整 `/mnt/vendor/persist/sensors/registry`（使 `sns_reg_version` 与 `registry/` 同时可见）后，`sensors-hal` 在 `0.012s` 发现 `registry_sensor`，`1.105s` 完成全部 SUID 发现 |
| 硬件底层实时读数（加速度计 / 陀螺仪 / 光感 / 磁力计 / RGB） | `DEVICE_VERIFIED` | 原厂 `/vendor/bin/sns_sensors_test_and_cal` 实测：`accel = (0.46, 0.12, 10.17)` m/s²、`gyro = (0.00, 0.00, 0.00)` rad/s、`ambient_light = 2.76 lux / 8647K`、`mag = (-204.31, -14.96, 506.75)` µT、`rgb` 实时返回 |
| Android `SensorService` 全量 41 项传感器 | `DEVICE_VERIFIED` | `dumpsys sensorservice` 报告 `Total 41 h/w sensors, 41 running 0 disabled`，包含 `bmi3x0` 加速度计/陀螺仪（400 Hz）、`tcs3408` 光感/RGB、`qmc630x` 磁力计（100 Hz）、`bu52053nvx` 霍尔开关及全部高通融合传感器；系统自动订阅 `bmi3x0 Accelerometer` 与 `Device Orientation` |

---

## 二、技术根因与完整方案

1. **硬件架构确认**：
   - TB371FC 全部物理传感器（BOSCH `bmi3x0` 加速度计+陀螺仪、ams `tcs3408` 环境光感+RGB、QST `qmc630x` 磁力计、ROHM `bu52053nvx` 霍尔开关）均挂接在 **SLPI（`remoteproc@5c00000`）** 下的 Qualcomm SEE（Sensors Execution Environment）。
   - `/dev/block/by-name/persist`（`/dev/block/sda2`）中完整保留了原厂 `/sensors/registry/sns_reg_version` 与 `/sensors/registry/registry/` 工厂校准和配置注册表。
2. **三个核心阻塞点及修复**：
   - **阻塞 1（SLPI 未启用）**：在 `board-ufs.dtb` 启用 `/soc@0/remoteproc@5c00000`（`status = "okay"`, `firmware-name = "qcom/sm8250/slpi.mdt"`，保留内存 `0x88c00000 / 0x1500000` 与原厂 `pil_slpi_region@88c00000` 一致），将原厂 `slpi.mdt` + `slpi.b00..b20`（7 MiB）与 `fastrpc.ko` 打入 `boot_a` initramfs。
   - **阻塞 2（原厂 `sscrpcd` 与主线 `fastrpc.ko` ABI 不兼容）**：原厂 `sscrpcd` 尝试打开 `/dev/sdsprpc-smd`（下游 `adsprpc` ABI），在主线 6.18 上报 `ENOENT`。采用开源 `linux-msm/hexagonrpc`（commit `3702396f`）静态交叉编译 arm64 `hexagonrpcd`，通过主线 `/dev/fastrpc-sdsp` 挂载 SLPI `sensorspd`（`INIT_ATTACH_SNS`）。
   - **阻塞 3（`hexagonrpcd` 虚拟目录屏蔽 `sns_reg_version`）**：上游 `hexagonrpcd/rpcd_builder.c` 仅映射 `registry/registry/`，导致 SLPI 访问 `.../registry/../sns_reg_version` 报 `ENOENT` 并尝试写 `temp.json` 失败。通过 [0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/sensors/0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch) 将 `persist/sensors/registry` 整体映射，问题彻底解决。
3. **冷启动持久化固化**：
   - 已更新 `pack-ack618-ufs-cloud.sh`：在 `fstab0` 增加挂载 `/mnt/vendor/persist`，在 `vendor-ufs.raw` 打包 `/vendor/bin/hexagonrpcd`、`/vendor/etc/hexagonrpcd-root/` 与 `init.tb371fc.adsp.rc`（自动启动 `pd-mapper` 与 `hexagonrpcd`，并停止不兼容的旧 `vendor.sensors`/`adsprpcd`/`cdsprpcd` 消除 logcat 刷屏）。

---

## 三、镜像与复现清单

- **`boot_a.img`**（`61,415,424` B，SHA-256 `82a48ad6da2abe562f764c9ddec2a418572e56abab108c7cbe1a7f38eff29249`）：已实机刷入并验证 ADSP + SLPI 双 `running`、`fastrpc.ko` 与 `qrtr-smd.ko` 就绪。
- **`hexagonrpcd` 编译复现命令**（在应用 `patches/sensors/0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch` 后）：
  ```sh
  aarch64-linux-gnu-gcc -O2 -static -Wno-unused-parameter \
    -Iinclude -I"$KERNEL_SRC/include/uapi" -DVERSION=\"git\" \
    libhexagonrpc/error.c libhexagonrpc/handle.c libhexagonrpc/hexagonrpc.c \
    libhexagonrpc/interface/remotectl.c libhexagonrpc/session.c \
    hexagonrpcd/apps_mem.c hexagonrpcd/apps_std.c \
    hexagonrpcd/interface/adsp_default_listener.c hexagonrpcd/interface/adsp_listener.c \
    hexagonrpcd/interface/apps_mem.c hexagonrpcd/interface/apps_std.c \
    hexagonrpcd/hexagonfs.c hexagonrpcd/hexagonfs_mapped.c \
    hexagonrpcd/hexagonfs_plat_subtype_name.c hexagonrpcd/hexagonfs_virt_dir.c \
    hexagonrpcd/iobuffer.c hexagonrpcd/listener.c hexagonrpcd/localctl.c \
    hexagonrpcd/rpcd.c hexagonrpcd/rpcd_builder.c \
    -lpthread -o hexagonrpcd
  ```
- 注：本次 `vendor-ufs.raw` 侧的 `/mnt/vendor/persist`、`pd-mapper` 与 `hexagonrpcd` 已在运行态全链路实机验收通过，持久化冷启动脚本已合入 `pack-ack618-ufs-cloud.sh`，待重打 `vendor-ufs.raw`/`super.img` 后可一并完成冷启动免手动验收。
