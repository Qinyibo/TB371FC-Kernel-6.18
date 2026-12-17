# TB371FC 板级硬件参考与未入库驱动补丁索引

本目录补充导出主机本机上对 **Linux 6.18 硬件适配与 4.19 基线对照** 直接有用的实测参考档案与驱动草稿，原目录均保持只读未改。

## 目录内容说明

| 路径 | 来源 | 对 Linux 6.18 / Android 16 移植的用途 |
|---|---|---|
| `R3_BOARD_DRIVER_GAPS.md` | 本机实测 DTBO + 原厂 Image 符号核对 | **板级真实 IC 核查总表**：明确了 `ktz8866a/b`、`mm8013c06` 电量计、BOE/Tianma `NT36532` 3K DSC、双 `goodix,fingerprint`、`nxp,ctn730`、`onnn,redriver` (`nb7vpq904m`)、`qcom,smb1390-charger-psy`（澄清 `SPINEL_CHARGER` 命名混淆）、`isentek,OCH8801-0` 霍尔（I2C `0x18`）、`hq_redriver,ps5169`（I2C `0x28`）等真实器件身份 |
| `R3F_DTBO_HARDWARE_INVENTORY.txt` | 本机 13 份 DTBO `dtc` 全量反编译统计 | 按节点/兼容串汇总的 DTBO 硬件清单，排查未明引脚与总线时直接检索 |
| `R3K_DRIVER_BY_COMPATIBLE.txt` | compatible 串与驱动映射汇总 | 按 DT 兼容串检索 4.19 对应驱动源码路径 |
| `vendor_build.prop` | 供体参考属性快照 | 参考只读属性对照 |
| `dtbo-dts/port-dtbo.*.dts` | 本机 `dtbo.img` 反编译全量 14 份 DTS（`port-dtbo.2.dts` 对应实机 `dtbo_idx=2`） | 写 6.18 设备树时直接查询真实 I2C 地址、GPIO、供电轨、面板初始化序列与 redriver/霍尔节点 |
| `wsl-ms-patches/` | WSL `/root/ms/src`（R108 衍生工作树未推送部分） | 含自写 **`ps5169.c`**（Parade PS5169 Type-C/DP linear redriver 驱动）+ `phy-msm-ssusb-qmp.c` PHY 参数联动补丁（做 6.18 Type-C USB3/DP 时直接参考），以及 `/proc/memory_monitor`、`/proc/nandswap`、KSU 差异与 `.config` |
| `k0-scripts/build_s6_boot.sh` | WSL `/root/k0/build_s6_boot.sh` | 展示 R108 原版 Clang 21.1.8 + GNU ld 2.42 + `DYNAMIC_SINGLE_CHIP=qca6390` + `Module.symvers` 对照 + `magiskboot` 重打包的完整参数 |

> 注：本目录**严禁**包含 `.pk8`/`.pem` 私钥、`.apk`/`.img`/`.bin`/`.dtb`/`.ko` 或任何大体积固件微码。
