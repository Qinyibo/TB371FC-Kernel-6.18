# 设备事实

| 事实 | 依据 | 范围 |
| --- | --- | --- |
| Lenovo TB371FC / Qualcomm SM8250 | 旧私有仓库与同型号 6.12 DTS | 板级身份 |
| Bootloader product `spinel`，当时 slot `a`，bootloader fastboot | 2026-11-20 在切换到离线优先前执行的只读查询 | 只证明当时的 bootloader 状态 |
| 历史 R108/KB50 #50 为 `4.19.325-perf+` | 旧仓库 `PROJECT-STATUS.md` 和 R5 历史交付记录 | 已存档组合 |
| R5 历史 system 为 Android 16 / SDK 36 | 2026-11-15 保存的 `getprop` 中的 `ro.build.version` 和 `ro.system.build.version` | 对照样本 |
| R5 的 vendor 实际属性为 Android 11 / SDK 30 | 对存档的 `vendor.img` 用 `debugfs` 读取 `build.prop` | 哈希已和 R5 清单对上 |
| R5 的 vendor VINTF device/kernel target level 为 5 | 同一镜像的 `/etc/vintf/manifest.xml` | 静态声明 |
| R5 / KEEP / OriginOS 移植样本使用 boot header v2 | 本地 boot 二进制头 | 三个已识别的历史镜像 |
| R5 历史分区列表无 `vendor_boot` 和 `init_boot` | 2026-11-16 交付说明引用 2026-11-15 的分区采样 | 当前 GPT 待后续授权复查 |

存档 boot 与 DTBO 已提供双 DSI 面板、SPI 触控和背光的候选板级参数，见[设备树证据](../../evidence/dtb/2026-11-20-r5-panel-topology.md)。

详细样本和哈希见[镜像证据](../../evidence/android/2026-11-20-offline-image-audit.md)。当前 ROM 的确切 system/vendor 组合仍待镜像取证。
