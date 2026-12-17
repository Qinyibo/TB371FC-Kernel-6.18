# Android 16 ACK 的 KMI 与 VINTF 初筛 · 2026-11-20

将 [R5/OriginOS 旧厂商模块](2026-11-20-legacy-module-abi.md)的 429 个去重版本化符号，分别与两条已锁定 ACK 中 `kernel_aarch64` 选入的 ARM64 KMI 清单对照。按相应的 `BUILD.bazel` 从 `gki/aarch64/symbols/base` 和 `aarch64_additional_kmi_symbol_lists` 构建并集。每份清单的 Git blob ID 均与已固定提交的树匹配，两个目标均启用 `trim_nonlisted_kmi`。来源为 [Android 16 的构建定义](https://android.googlesource.com/kernel/common/+/14d40582269013a9bc6df12b2479da18f27e3d33/BUILD.bazel)和 [Android 17 的构建定义](https://android.googlesource.com/kernel/common/+/2f7358ff0815e14b5f83bbdd3b61df98289930fe/BUILD.bazel)。

| 候选目标 | 清单文件 | 清单去重符号 | 旧模块同名 | 旧模块未列 |
| --- | ---: | ---: | ---: | ---: |
| `android16-6.12` | 43 | 10,704 | 266 | 163 |
| `android17-6.18` | 28 | 9,835 | 261 | 168 |

| 旧模块 | 请求项 | Android 16 名称命中 | Android 17 名称命中 |
| --- | ---: | ---: | ---: |
| `lcd.ko` | 24 | 17 | 17 |
| `llcc_perfmon.ko` | 24 | 22 | 21 |
| `mpq-adapter.ko` | 29 | 13 | 13 |
| `mpq-dmx-hw-plugin.ko` | 83 | 37 | 36 |
| `msm_11ad_proxy.ko` | 81 | 51 | 51 |
| `rdbg.ko` | 35 | 30 | 30 |
| `usf_dlkm.ko` | 56 | 41 | 41 |
| `wil6210.ko` | 233 | 158 | 155 |

逐模块行的符号有重叠。名称命中只表明清单有该名称，CRC、结构布局、实际导出和模块装载仍待实编验证。旧模块写死的 `4.19.325-perf+` vermagic 也将阻止直接加载。优先判定 Android 服务实际依赖，再把所需驱动对接到新内核 API 或厂商重编路径。对 WiGig 的 `wil6210.ko` 与 QCA6390 WLAN 分别立项。

## OriginOS iter35 的 VINTF 选择

从同一 [OriginOS 存档 system/vendor](2026-11-20-offline-image-audit.md)用 `debugfs` 读出以下组合声明。

| 来源 | 静态声明 |
| --- | --- |
| vendor device manifest | device FCM `5`，kernel target-level `5` |
| system matrix level `5` | `4.14.180`、`4.19.110`、`5.4.61` |
| system matrix level `202404` | `6.1.0`、`6.6.0` |
| system matrix level `202504` | `6.12.0` 及对应内核配置规则 |
| 该 system 直接矩阵中的 `6.18` 项 | 未发现 |

AOSP Android 16 的 libvintf 用 GKI release 信息推断 kernel FCM。运行时有 uname 推断时优先使用该值，并记录与 manifest 声明的差异。缺少运行时信息时会回退到 device manifest。离线检查需提供实编 ACK 的 kernel release 和配置，分别检验 device HAL FCM 与 kernel FCM。先保留原始声明和样本，再对选定候选做匹配。来源为 [VINTF 匹配规则](https://source.android.com/docs/core/architecture/vintf/match-rules)、[Android 16 RuntimeInfo.cpp](https://android.googlesource.com/platform/system/libvintf/+/refs/tags/android-16.0.0_r1/RuntimeInfo.cpp)和 [Android 16 VintfObject.cpp](https://android.googlesource.com/platform/system/libvintf/+/refs/tags/android-16.0.0_r1/VintfObject.cpp)。

这些是清单和源码检查，尚无合并全部分区片段的 `checkvintf` 结果、完整 GKI 构建或真机结果。当前移植中的 ROM 有自己的镜像组合，仍待确认。
