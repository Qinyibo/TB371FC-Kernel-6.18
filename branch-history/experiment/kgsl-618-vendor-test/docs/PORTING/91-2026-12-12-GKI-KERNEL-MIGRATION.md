# 91 — 内核 GKI 化：Image + /vendor/lib/modules（保留原分区）

> 状态：`BUILD_ONLY`（编译链已落地，真机未验证）
> 日期：2026-12-12
> 适用：TB371FC / SM8250 / ACK 6.18.65（`c22205f6`）
> 基线：`codex/third-party-os-base`

## 1. 为什么要改

原来的内核是 **Linux 化单体内核**：`tb371fc_defconfig` 把显示、GPU、触摸、摄像头、Venus、音频等全部编进 `Image`，`boot_a` 一个分区装完，改任何驱动都要重刷 boot。

GKI 化把内核拆成两层：

| 层 | 内容 | 位置 |
|---|---|---|
| GKI Image | 平台核心：CPU/内存/中断/timer/IOMMU/SMMU/CLK/PINCTRL/INTERCONNECT/REGULATOR/SPMI/TSENS/UFS/USB/GENI/RPMSG/REMOTEPROC | `boot_a`（原分区不变） |
| vendor modules | 设备驱动：DRM/MSM 显示与 GPU、面板、背光、触摸、指纹、摄像头、Venus、音频、Wi-Fi/蓝牙、电量计 | `/vendor/lib/modules`（vendor 分区） |

**不改分区表，不新增 `vendor_dlkm`，不改 `vendor_boot`。** 模块走 vendor 分区的 `/vendor/lib/modules`，由 Android init 的默认模块搜索路径加载。

## 2. 实际改动

### 2.1 配置

新增 `hardware/tb371fc/configs/tb371fc_gki_defconfig`（由 `tb371fc_defconfig` 派生，11852 行，其中 `=m` 1212 项），核心差异只有一条：

```
-CONFIG_DRM_MSM=y
+CONFIG_DRM_MSM=m
```

`CONFIG_DRM=y` 保留（框架内置），`DRM_MSM_*` 子项随 `msm.ko` 进模块。触摸、摄像头、Venus、音频、BT、指纹在基线配置里本来就是 `=m`，无需再改。

### 2.2 构建入口

新增 `scripts/third-party/kernel-gki.py`：

```bash
# 1) 准备源码（与 kernel.py 相同的固定上游与补丁系列）
python3 scripts/third-party/kernel.py prepare /path/to/ack-61865

# 2) 构建 GKI Image + 全部模块
python3 scripts/third-party/kernel-gki.py build /path/to/ack-61865 out-gki \
    /path/to/clang-r596125 /path/to/firmware/tb371fc --jobs 4

# 3) 按依赖闭包打包到 vendor 分区根
python3 scripts/third-party/kernel-gki.py package out-gki /path/to/vendor-root
```

`package` 会用 `depmod -b` 生成依赖表，从 `VENDOR_ROOT_MODULES` 出发做闭包，只把真正需要的 `.ko`、`modules.dep`、`modules.load`、`SHA256SUMS` 放进 `vendor-root/lib/modules/`。

### 2.3 启动链

`boot_a` 打包方式不变（boot header v2，`Image` + `board-ufs.dtb`），仍沿用
`scripts/los23/native/pack-ack618-ufs-cloud.sh` 的 mkbootimg 流程；区别只是 `Image` 不再包含 DRM/MSM 等设备驱动，体积更小。

模块加载顺序写在 `vendor/lib/modules/modules.load`，由 init 的 `LoadModulesFromFile` 读取；`msm.ko` 排在最前，保证显示尽早可用。

## 3. 关键取舍

1. **显示驱动模块化的代价**：`msm.ko` 在 `/vendor` 挂载后才能加载，开机 logo / 首帧会比单体内核晚。如果实测黑屏时间不可接受，可把 `msm.ko` 和面板驱动放入 first-stage ramdisk（需要改 `boot_a` 的 ramdisk，但不动分区）。
2. **不是 Google 认证 GKI**：`Image` 仍含 SM8250 平台核心（CLK/PINCTRL/SMMU 等），不是可跨设备替换的通用 GKI。这里的「GKI 化」指**Image 与 vendor modules 分层**，与 KMI 认证无关。
3. **KMI 约束**：vendor modules 只能调用 `Image` 导出的符号。当前配置同源编译，符号自然匹配；后续若单独升级 `Image`，必须先跑 `modpost` 全量校验。
4. **模块签名**：基线未启用 `CONFIG_MODULE_SIG_FORCE`，自编译模块可直接加载；若目标系统启用强制签名，需要补签。

## 4. 构建产物

| 产物 | 路径 | 说明 |
|---|---|---|
| GKI Image | `out-gki/arch/arm64/boot/Image` | 不含 DRM/MSM |
| 模块 | `out-gki/**/*.ko` | 全量 |
| vendor 模块集 | `<vendor-root>/lib/modules/` | 依赖闭包 + `modules.load` |

<!-- BUILD_RESULT -->
### 4.1 本次构建结果（2026-12-12）

| 项 | 值 |
|---|---|
| 源码 | ACK 6.18.65 `c22205f6`，补丁系列后树 `26fcec53` |
| 工具链 | clang-r596125（Android clang 22.0.2） |
| 配置 | `tb371fc_gki_defconfig`，`=m` 1212 项 |
| GKI Image | `48,359,432` 字节，SHA-256 `623fe1e4c84bfdeeca23ac722f6240d7678e04e5592782a0fedb55a0fe83cbaa` |
| kernel release | `6.18.65-tb371fc-android16-firststage+` |
| 全量模块 | 1373 个 `.ko`（含无关驱动） |
| 打包进 vendor | **58 个 `.ko`**，135 MB（依赖闭包） |
| vermagic | `6.18.65-tb371fc-android16-firststage+ SMP preempt mod_unload modversions aarch64` |

58 个模块覆盖：`msm`、`panel-novatek-nt36523`、`tb371fc-ktz8866`、`nt36523_ts`、
`tb371fc_qseecom_compat`、`tb371fc_goodix_fp`、`venus-core/dec/enc`、`qcom-camss`、
`s5k4h7`、`hi1339-raw`、`tb371fc_gt9772`、`snd-soc-tfa98xx`、`snd-soc-sm8250`、
`mm8013`、`btqca`、`ath11k`、`ath11k_ahb`、`ath11k_pci`，以及 `drm_*`、`cfg80211`、
`mac80211`、`snd-*`、`videobuf2-*` 等依赖。

## 5. 真机验证清单（未执行）

1. `boot_a` 刷入新 `Image`，确认能过 first-stage、`/vendor` 挂载成功。
2. `adb shell ls /vendor/lib/modules`，确认 `msm.ko` 等在位。
3. `adb shell dmesg | grep -E 'msm|panel|ktz8866'`，确认模块加载与 probe。
4. `adb shell dumpsys SurfaceFlinger | head`，确认显示栈起来。
5. 触摸、摄像头、Venus 解码、音频、Wi-Fi/蓝牙逐项回归（参考 `docs/features/`）。
6. 记录首帧时间，与单体内核对比，评估是否要把 `msm.ko` 前移。

## 6. 回退

`boot_a` 刷回单体内核 `Image` 即可；vendor 分区的 `/vendor/lib/modules` 不影响单体内核启动（无模块引用），可保留或删除。
