# TB371FC Linux 6.18.65 -> AOSP 17 QPR2 (SDK 37.2) 迁移评估与离线避坑手册

- **基线分支**：`collab/tb371fc-bringup-20261207`（commit `e9d7367bc6f42be748ecf51f733b5c0912720b07`，2026-12-07）
- **当前运行栈**：Android 16（LineageOS 23 基线）+ Linux 6.18.65 + 开源 HAL 栈（Mesa 25.2.8 Turnip / Minigbm / Open Composer / AIDL V4L2 Codec2）
- **目标平台**：Android 17 QPR2（SDK 37.2，AOSP 默认安全补丁级别 `2026-12-01`）
- **核心策略**：**复用已验证的 Linux 6.18.65 内核与 8 个 OOT `.ko`，首轮保持原 `ro.vendor.api_level`（不强升 `202604`），以最小改动跑通原生 AOSP 17 QPR2 并同步根治界面/动画割裂问题。**

## 1. TB371FC Linux 6.18.65 已实机验证基线

以下模块已在 `collab/tb371fc-bringup-20261207` 与 `tools/bringup-20261207/` 实机验证通过，升级 AOSP 17 QPR2 时应视为“受保护基线”：

1. **原生 UFS 启动**：脱离早期 kexec/SD/USB NBD 方案，原生 UFS 冷启动直达桌面。
2. **显示、触控与 GPU**：天马屏 NT36523 支持 `144Hz / 120Hz / 60Hz`；Adreno 650 + Mesa 25.2.8 Turnip + Minigbm + Open Composer + DMA-BUF system heap 通过 `app-stability-v2-turnip` 与 `smoothness-v2`（GPU/UFS devfreq）。
3. **音频与硬解**：ADSP/QDSP6 + 四颗 TFA9894 功放（QS）+ 64 位原生 Audio HAL 跑通；Venus AVC/HEVC 硬解已持久化为 AIDL V4L2 Codec2。
4. **双摄与手电筒**：后摄 S5K4H7（含 GT9772 AF）+ 前摄 HI1339 双摄冷启动切换已验证，已移除 `zz_tb371fc_unavailable_front.xml`；手电筒 OOT `tb371fc_torch.ko` 与自定义 `camera-af-torch.qcom.so` 已实机验证。
5. **传感器、手写笔与键盘**：可写 RAM `hexagonrpcd` + ADSP/SLPI 交接实现 10ms 冷启动（41 项传感器、自动旋转、AP500U 手写笔）；Pogo 磁吸键盘（`17EF:6175`）插拔上报已修复。
6. **电源、USB、无线与安全**：息屏 DWC3 防断连、PD/PPS & SMB5 ICL OOT 模块、QCA6390 Wi-Fi 扫描、指纹/Gatekeeper/UFS RPMB（`tb371fc_qseecom_compat.ko` + `sg.ko` + `tb371fc_km64_hmac_init`）已验证。

> **架构红利**：因为 TB371FC 已经完成了 Linux 6.18.65 + DMA-BUF heap + 开源图形/编解码栈迁移，Android 17 淘汰旧内核的四大硬门槛（fscrypt session keyring 移除、BPF 5.10+ 要求、ION 彻底移除、`CAP_BPF/CAP_PERFMON`）均已提前跨过。

## 2. 升级 AOSP 17 QPR2 变更评估矩阵

| 模块 | 级别 | Android 17 / QPR2 变化 | TB371FC 处理动作 |
| :--- | :--- | :--- | :--- |
| **`ueventd.rc` 路径** | **必改** | 仅解析 `/vendor/etc/ueventd.rc`，不再解析 `/vendor/ueventd.rc` | 确认 `/dev/qseecom`、`/dev/kgsl-3d0`、`/dev/sg*`、相机与传感器节点规则全在 `/vendor/etc/ueventd.rc` |
| **只读源码树构建** | **必改** | Android 17 默认 AOSP 源码树只读，编译期写源码目录直接报错 | 确保所有自定义脚本仅写入 `OUT_DIR`，不得修改源码树 |
| **废弃属性与隐藏 API** | **必改** | QPR2 移除 `ro.surface_flinger.supports_background_blur`；QPR1 禁用 `IActivityManager.setProcessImportant`；`LockPatternUtils#getLockoutAttemptDeadline` 改名 `getLockoutEndTime` | 清理 `vendor.prop`/device tree 中的模糊属性；检查自定义系统应用/补丁 |
| **ION 彻底移除** | **必查** | 平台移除 `/dev/ion` 的 `file_contexts` 与 `ion_device` SELinux 规则 | 排查指纹/TEE/Camera 残留闭源库是否仍有 `/dev/ion` 打开调用 |
| **VINTF / FCM 与 HIDL** | **必查** | AOSP 17 兼容矩阵从 Level 7 起步，新设备目标 `202604`；移除 HIDL `lights`/`dumpstate`，`libui` 在 API 36+ 默认只加载 `IMapper 4.0+` | 首轮保持现有 `ro.vendor.api_level` 不强升 `202604`；核查 Audio/Camera/Lights/Power/Fingerprint 残留 HIDL 与 `LEGACY_GRALLOC` 需求 |
| **SELinux `memfd_class`** | **条件触发** | 仅当 `Vendor API >= 202604` 且内核 `>= 6.12` 时强制要求 `policycap memfd_class;` 与 `memfd_file` 规则 | 首轮不升 `202604` 时可先不动；后续若升级 `202604`，在 `BOARD_VENDOR_SEPOLICY_DIRS` 启用并验证 `cat /sys/fs/selinux/policy_capabilities/memfd_class` |
| **自定义 HAL 与 OOT `.ko`** | **核对链接** | 复用 6.18.65 内核时 8 个 OOT `.ko` 无需重编；平台库 ABI 变化会影响 `.so` | 重点随 AOSP 17 重编并验收 `camera-af-torch.qcom.so` 与 `Mesa 25.2.8 Turnip` |
| **内存新栈（`Memory Limiter` / `mmd` / QPR2 进程级 ZRAM 回写）** | **核对配置** | `Memory Limiter` 需 cgroup v2 + `CONFIG_MEMCG`；QPR2 进程级 ZRAM 回写需 `CONFIG_CACHED_APPS_FREEZER` + `CONFIG_ZRAM_ANDROID_IOCTL` | 确认内核开启 `CONFIG_MEMCG` 与 freezer；若缺 ACK ZRAM ioctl，`mmd` 会安全记录 `SKIPPED_UNSUPPORTED_BY_MMD` 不阻塞启动；UFS 后续开启回写必须用独立 `dm-default-key` 分区，严禁生产用 `/data` loopback 文件 |
| **eBPF 内核遥测（QPR2）** | **可选** | 新增 `/sys/fs/bpf/kernelstats/`，基于 BTF/CO-RE 上报 `statsd` | 核对 `CONFIG_DEBUG_INFO_BTF`；不支持时 `bpfloader` 自动跳过 |
| **硬件封装密钥 `wrappedkey`** | **禁止修改** | Android 17 新机改用内核 ioctl + `wrappedkey`（磁盘格式变更） | **严禁改动现有 fstab 加密字段**，升级设备必须沿用原配置 |

## 3. 全网实战避坑清单（Offline Pitfalls）

1. **`ueventd.rc` 放错路径导致 TEE 与显示全崩**：多个 Android 17 实战移植（Pixel 3a LineageOS 24、Galaxy A53 AOSP 17 GSI）均首轮踩中此坑，`/dev/qseecom` 与 `/dev/kgsl-3d0` 停留在 root-only 导致 Keymaster/Gatekeeper/SurfaceFlinger 连续 abort。
2. **不要首轮同时拉高 `ro.vendor.api_level`**：沿用原 `ro.vendor.api_level` 可让 Treble 走旧 FCM 兼容矩阵，避开首轮强制重写 `memfd_class` 全量策略。
3. **`gralloc-mapper is missing` 崩溃**：`libui` 在 API 36+ 默认只认 `IMapper 4.0+`，若 Minigbm/显示栈版本不匹配，需在 Soong 配置确认 `LEGACY_GRALLOC` 或升级 Mapper。
4. **MindTheGapps 17 的 EROFS APEX 挂载**：GApps 17 将 Play Services 打包为 EROFS 格式 APEX，6.18 内核务必确认 `CONFIG_EROFS_FS=y`。覆盖升级后手动运行 `cmd package bg-dexopt-job` 编译至 `speed-profile` 可大幅消除掉帧。
5. **上游 6.18 LTS vs 官方 `android17-6.18` GKI**：保持当前 6.18.65 基线、按需 cherry-pick ACK 补丁（如 ZRAM ioctl）比强换官方 GKI 重编全部 OOT `.ko` 更稳。
6. **SELinux 与 `/metadata` 早期日志限流**：首轮务必 `permissive` 进桌面一次性收全 `avc: denied` 再切 `enforcing`；若使用 `/metadata` 记录早期日志，务必限流轮转以防写满导致 vold/aconfig 异常。
7. **防 `repo sync` 覆盖与宿主机环境**：所有平台仓改动必须登记在 `local_manifest.xml`；AOSP 17 QPR2 宿主机测试/CTS-V 要求 **Python >= 3.12**；源码 + 编译目录预留 **500–600 GB** 磁盘。

## 4. 针对“系统割裂 / 相机返回动画互斗”的原生化收口方案

前期在 LOS 上叠加脚本热修复容易引发框架、WMShell、HWC 与刷新率策略互相打架，切到原生 AOSP 17 QPR2 时同步按以下 3 点收口：

1. **HWC 过渡动画期 Client Fallback**：在 Open Composer（`drm_hwcomposer`）遇到 Predictive Back 缩放、非整数变换或圆角遮罩的 `SurfaceView` 图层时，强制回退到 GPU Client Composition，动画结束后再切回硬件 Overlay，消除预览画面与外框动画错位。
2. **用 SurfaceFlinger 原生帧率投票替代硬切 modeset**：排查 `smoothness-v2` 中退出相机瞬间触发的 `60Hz <-> 120/144Hz` Camera auto-switch，避免在返回过渡动画中途触发面板硬 modeset 导致 VSync 跳变与动画回弹。
3. **用标准 Android 17 平板 RRO 收编大屏策略**：使用 `tools/aosp17-qpr2/overlays/frameworks/base/core/res/res/values/config.xml` 统一管理大屏相机方向兼容（`config_isCameraCompatSimulateRequestedOrientationTreatmentEnabled` 等），删除散落在启动脚本或 LOS 层的重复方向/模糊覆盖。

## 5. 参考资料

- [Android 17, QPR1, and QPR2 Release Notes (AOSP)](https://source.android.com/docs/whatsnew/android-17-release)
- [Android 17 QPR2 is live in AOSP (Android Developers Blog)](https://developer.android.com/blog/posts/android-17-qpr-2-is-live-in-aosp)
- [android17-6.18 GKI Release Builds](https://source.android.com/docs/core/architecture/kernel/gki-android17-6_18-release-builds)
- [SELinux Policy Compatibility (`memfd_class`)](https://source.android.com/docs/security/features/selinux/compatibility)
- [Per-process ZRAM Writeback (Android 17 QPR2)](https://source.android.com/docs/core/perf/zram-writeback)
- [Collect Kernel Telemetry with eBPF (Android 17 QPR2)](https://source.android.com/docs/core/architecture/kernel/kernel-telemetry)
- [Memory Limiter](https://source.android.com/docs/core/perf/memory-limiter) / [Memory Management Daemon (`mmd`)](https://source.android.com/docs/core/perf/mmd)
- [LineageOS 24.0 (Android 17) Real-World Porting Pitfalls](https://dev.to/gde/android-17-on-a-49-kernel-lineageos-240-on-the-pixel-3a-1mok)
- [AOSP 17 GSI on Samsung A53 (Treble / ueventd Analysis)](https://gist.github.com/josephspurrier/63596ccb610df093683b22e2563c6abf)
