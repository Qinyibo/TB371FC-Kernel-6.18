# 56 · 传感器冷启动持久化验收 + AP500U 主动手写笔 (`NVTCapacitivePen`) 原生点亮

- **日期**：2026-12-05 19:29–19:39 CST（UTC+8）
- **设备**：`device01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **内核**：`6.18.65-tb371fc-android16-firststage+ #7 SMP PREEMPT Sat Dec 5 11:07:46 CST 2026 aarch64`（无需重新编译内核）
- **基线提交**：`a2e898cffdfc8c2080a5c0fa737721a40302ad1d`（`collab/ack618-usb-bugfix`）
- **打包脚本**：[pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)
- **脱敏原始证据**：[2026-12-05-coldboot-sensors-and-ap500u-stylus.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-05-coldboot-sensors-and-ap500u-stylus.txt)

---

## 一、实机验收结果汇总

| 验证项目 | 验证等级 | 关键实机证据 |
| --- | --- | --- |
| 冷启动自动挂载 `/mnt/vendor/persist` + `pd-mapper` + `hexagonrpcd` | `DEVICE_VERIFIED` | 免任何手动命令，开机自动挂载 `sda2 -> /mnt/vendor/persist`，`slpi`/`adsp` 双 `running`，`hexagonrpcd` 与 `pd-mapper` 稳定常驻 |
| 冷启动免手动 ADSP QDSP6 APR 全绑定 | `DEVICE_VERIFIED` | `aprsvc:service:4:{3,4,7,8}` 自动绑定 `q6core`/`q6afe`/`q6asm`/`q6adm` |
| 冷启动免手动底层物理传感器读数 | `DEVICE_VERIFIED` | 开机后直接读取 `accel=(6.08, 1.42, 8.06)` m/s²、`gyro=(0.12, -0.00, 0.13)` rad/s、`als=20.24 lux / 6634K` |
| 冷启动 Android `SensorService` 竞态 | `PARTIAL` | `hexagonrpcd` 在 `post-fs-data` 启动与 `sensors@2.0-service.multihal` 存在 ~0.2s 竞态导致 `SensorService` 首次查询为空；已将 `pd-mapper` 与 `hexagonrpcd` 提前至 `on fs` 启动（待下次重打 `vendor-ufs.raw` 复验） |
| AP500U 主动手写笔 (`NVTCapacitivePen`) 原生注册与 Android 接管 | `DEVICE_VERIFIED` | `novatek,pen-support=1` + `novatek,stylus-resol-double=1` 生效；`/dev/input/event4` 注册 `NVTCapacitivePen`，具备 `18400×29440` 超分坐标、`0..4095` 4096 级压感、悬停、`±60°` 倾角、双侧键（`BTN_STYLUS`/`BTN_STYLUS2`），`dumpsys input` 确认 `Enabled: true` |

---

## 二、关键技术细节

1. **修复传感器冷启动 SLPI crash**：
   - 首轮固化测试中 `hexagonrpcd` 放于 `class core` 且 `/mnt/vendor/persist` 未提前挂载，导致 SLPI 读空目录触发 `fatal error`。
   - 改为在 `init.tb371fc.adsp.rc` 的 `on fs` 阶段挂载 `/dev/block/by-name/persist -> /mnt/vendor/persist`，并紧接着 `start vendor.tb371fc_pd_mapper` 和 `start vendor.tb371fc_hexagonrpcd_sdsp`，既保证 SLPI 永不读空目录，又早于 `class hal` 的 `sensors@2.0-service.multihal` 启动，消除开机竞态。
2. **启用 AP500U 主动手写笔（免蓝牙配对落笔即写）**：
   - 核对原厂 `recovery_dtbo` `fragment@70` 与内核 `drivers/input/touchscreen/nt36523/nt36xxx.c`，在 `board-ufs.dts` 的 `touchscreen@0` 节点补上 `novatek,pen-support;` 与 `novatek,stylus-resol-double;`。
   - 开机 `3.039s` 注册 `/dev/input/event4` (`NVTCapacitivePen`)，`3.291s` 自动启用笔输入设备并由 Android `InputReader` 接管。

---

## 三、镜像哈希

- `boot_a.img`：`61,919,232` B，SHA-256 `1ea7cb1d826e61d2edf95f919e4c4f7cf80d747352183f8186d18564a8954d55`
- `vendor-ufs.raw`：`502,407,168` B，SHA-256 `66685e0c9ecf09ad72dc59b821451d47bae14fe825b36d7b0470aed6a5b03165`
