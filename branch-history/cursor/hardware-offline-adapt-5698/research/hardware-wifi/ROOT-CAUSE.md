# Wi-Fi 故障树

当前桌面镜像没有分类日志。下面每一层都标了证据，不允许跳层。

| 类 | 含义 | 支持 | 反证 / 缺口 |
|---|---|---|---|
| A | 设备未枚举 | 桌面 DTB 很可能没包含 0007/0003 的 PCIe 启用。显示成功镜像的文档没有 PCIe 枚举记录 | 没有 test-156 的 lspci。可能其实已经枚举，只是没人看 |
| B | 驱动未绑定 | `ATH11K_PCI=m`。成功 initramfs 未必打包了该模块 | 同上，缺 lsmod |
| C | 固件未启动 | 6.18.64 上曾经因为没有板级 ELF 读到 chip 0 / board 255 后返回 -2。修法是指定键的 `board-2.bin` | 那次失败已经在 6.18.64 上修好。ACK 镜像有没有这份文件未知 |
| D | wlan0 未创建 | 固件起来后 ath11k 才会建接口。MHI/QRTR/QMI 任一失败都会停在这里 | 6.18.64 已经越过这层 |
| E | Linux 正常，HAL 不工作 | 产品是 TrebleDroid GSI（test-067：`lineage_arm64_bvN4` / `tdgsi_arm64_ab`）。GSI 走 nl80211，不走原厂 CNSS HAL | 6.18.64 扫描时没有 Android。桌面镜像还没有 iw 扫描记录 |
| F | 能扫不能连 | 没有任何关联实验 | 无 |
| G | 能连不能拿 IP | 无 | 无 |

## 现在最该验证的假说

**H1（优先）**：ACK 桌面镜像根本没启用这份已扫描通过的 PCIe 描述，也没有把 `ath11k_pci.ko` 和 `board-2.bin` 放进运行时。类 A 或 B。支持：Wi-Fi 成功记录只存在于 6.18.64 隔离镜像；之后的 ACK 轮次文档都在做显示和内存。反证：没有人在 test-156 上读过 sysfs，所以 H1 仍是假说。

**H2**：DTB 和模块都在，但固件键或监管库路径变了，停在类 C。支持：历史上确实发生过缺 board file。反证：修好的文件哈希已记录，只要原样放回就不应再走那条失败。

**H3**：内核扫描正常，TrebleDroid 的 wpa_supplicant/wificond 没认到 wlan0。只有 H1/H2 被分类脚本否定之后才允许做。

不要用 IOMMU bypass 解释任何一类。6.18.64 扫描时 IOMMU 是开着的（该镜像同时要求保留硬件看门狗，且项目红线禁止关 IOMMU）。如果 ACK 上出现 SMMU fault，停下来采集 IOVA，不要改 SID。

## 成功标准

1. `classify-wifi.sh` 先在**未改**的成功镜像上跑完，类被写进文件。
2. 独立 recovery（仍带 `mem=4608M`）枚举 `17cb:1101`，ath11k 打印与 6.18.64 相同的 chip/board id，`iw dev wlan0 scan` 退出 0 且 BSS>0。
3. 在此之后 Android 能扫描并完成一次获准 AP 的关联和 DHCP。第 3 步失败不再改 DTS。

## 失败后的分支

- 类 A 且 dtsi 标签在 ACK 源码里对不上：停。把缺的标签名记下来，不要换一套别的机器的供电。
- 类 C：只替换固件包，不改驱动。
- 类 E：只查 wpa_supplicant、`wifi.interface`、SELinux avc。不重编内核。
- 扫描成功但一关联就重启：回到 Fastboot，保留镜像，不要关看门狗。2026-11-26 recovery 里 CNSS 缺固件会主动请求重启；ath11k 路径不应再走 CNSS 重启，若 dmesg 出现 `cnss` 重启请求，说明原厂 recovery 的 CNSS 还在，而不是第二阶段 ath11k。
