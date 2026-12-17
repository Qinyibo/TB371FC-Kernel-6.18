# Wi-Fi 证据

## 已证实（这台 TB371FC）

来源：`docs/PORTING/28-2026-11-28-QCA6390-SCAN.md`，摘录 `evidence/qca6390/2026-11-28-oem-bdf-scan.txt`。

| 项 | 值 |
|---|---|
| 日期 | 2026-11-28 |
| 内核 | Linux **6.18.64** `fd7cfd39c88596fec816639ad83cbf3e9d316372`，不是 ACK 6.18.65 |
| 工具链 | Clang/LLD 21.1.8 |
| 镜像 | `tb371fc-m2-qca6390-oem-bdf.img` SHA-256 `c4d18bd7e686272f1a53e3c6a5982de48da549da58132480c88d7d0dc4bd90ba` |
| PCIe | `0000:01:00.0` 厂商 `0x17cb` 设备 `0x1101` 子系统 `0x17cb:0x0108` |
| 芯片 | `chip_id 0x0` `chip_family 0xb` `board_id 0xff` |
| 固件 | `fw_version 0x10121492`，构建时间戳 `2021-11-04 11:23` |
| 板级文件 | 同机 `bdwlan.elf` SHA-256 `4e4cb97e7834b8840a328b70565de8996aeef9b6323226f70e90a567895c83ad`，打成单条目 `board-2.bin`，键 `bus=pci,qmi-chip-id=0,qmi-board-id=255`，容器 SHA-256 `9cbc5ea36825d410f1013f0c6feca5a53757123c430f84ff03e3e1ecc7b8bf39` |
| amss.bin | `8ab2a06422e3989012df423bb6a156fde2c3feb4cd5db4c5d3588f674dc872ff` |
| m3.bin | `1921d25edb52f90a7a0acc7275861e14399f904d579aae9f7ab1c4d28533fad6` |
| 结果 | 两次独立启动都注册 `phy0`，`iw` 扫描退出码 0。BSS 29（2.4G 22）和 23（2.4G 15） |
| 未做 | 关联、DHCP、双向流量、Android HAL |
| 内存 | 该轮是完整约 7.17 GiB 诊断镜像，**不是** 现在的 `mem=4608M` 桌面基线 |

设备树来源：`patches/prototype/0003-arm64-dts-tb371fc-add-qca6390-pcie0-variant.patch` 里的 `sm8250-lenovo-tb371fc-qca6390.dtsi`。诊断档启用方式：`patches/diagnostic/0007-arm64-dts-qcom-enable-qca6390-in-tb371fc-kexec-profile.patch`。0007 还会再包含 `s5a.dtsi`；ACK 显示档如果已经包含 s5a，不能再包含一次。本目录的 0001 只加 qca6390。

ACK 配置档案 `configs/tb371fc-ack61865-test121b.config` 已有：

- `CONFIG_PCIE_QCOM=y`（约 1904 行）
- `CONFIG_MHI_BUS=m`、`CONFIG_QRTR_MHI=m`
- `CONFIG_ATH11K=m`、`CONFIG_ATH11K_PCI=m`（3367–3369 行）

这只说明 **test-121b 的 .config 能编出模块**。没有证据表明 test-155/156 的 initramfs 里已经放入 `ath11k_pci.ko`，也没有证据表明桌面 DTB 打开了 `pcie0`。

## 原厂侧

`host-work/board-reference/dtbo-dts/port-dtbo.2.dts` 是本机 DTBO 反编译（README 写明 `port-dtbo.2.dts` 对应实机 `dtbo_idx=2`）。Wi-Fi 功能节点不在这个 overlay 的已解析片段里；QCA6390 的 PCIe 描述在原厂基础 DTB，仓库里没有那份基础 DTB 原文。DTBO 里能确定的是蓝牙平台节点，见蓝牙研究线，不能把它当成 Wi-Fi 传输。

原厂 CNSS 在 board id `0xff` 时选择 `bdwlan.elf`。ath11k 用 ELF 魔数走 ELF QMI。这是 2026-11-28 文档引用的下游行为，并且该板级文件在 6.18.64 上让扫描通过。

## 当前成功镜像缺的证据

桌面基线（test-154 到 test-156）的日志主题是显示、内存、背光、触控。仓库里没有这一镜像的 `lspci`、`ath11k` dmesg、`/sys/class/net/wlan0`。所以**不能**把“设置里打不开 Wi-Fi”写成驱动故障。

## 上游对照（未在本机复验）

- ACK 工作树记录在 `ACK-KNOWLEDGE.md`：`src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`。本离线环境没有这棵树，不能跑 `dtbs_check` 或 modpost。
- 主线 ath11k PCI 绑定 `pci17cb,1101` 与真机设备号一致。
- 同型号 6.12 参考 `oproskyrin/TB371FC-6.12` @ `d157b92721fbeeab823f56a677b3593babf3afe6` 被 0003 的 dtsi 当过草稿来源；**真机扫描成功才是本机 GPIO20 / 供电标签可用的理由**，不是“另一台 870 可以”。
