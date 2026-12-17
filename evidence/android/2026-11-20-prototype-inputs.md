# 六项原型实验的离线输入

当前阶段保留两个历史 vendor 样本作为对照，分别为 ColorOS 16 R5 和 OriginOS iter35。对两个镜像以只读 `debugfs dump` 读取下列 `/firmware/` 文件，逐项 SHA256 相同。本次只记录文件身份，运行时加载待验证。 [历史镜像与哈希](2026-11-20-offline-image-audit.md)

| 文件 | 两份样本相同的 SHA256 |
| --- | --- |
| `novatek_ts_fw_boe_6.bin` | `6611efef1126dad4ef588311a7bbbf54503d03afdf7d972d4bf14c44567bf3c4` |
| `novatek_ts_tm_fw_6.bin` | `9e8642c6c0d2f27a99d64e318b9fefa41c507356008ead7c15bc4aba18c36574` |
| `a650_gmu.bin` | `df79fa8482fcc7587bb239b9c9e2b24bce4729893b990fe3f82b30da8175b01c` |
| `a650_sqe.fw` | `b4c27420fd6a5c6b511b254cc0fad8cdd40eea38ceb3418f895a1084f4460487` |
| `a650_zap.mdt` | `61269235aed0949659580859c8694eaf5a9744aaa0ffa6ef1f5125ab3bf8083a` |
| `a650_zap.b00` | `ec9b9d5a67456384809624b14a00d15d36297e5f2e75728504cd872bc95e0947` |
| `a650_zap.b01` | `134aa6dd25db423d3f6e5f04923c9cf0efbdd647bf706962dc69922872dde89e` |
| `a650_zap.b02` | `a415e5452fa8f597670a6e51010e97bfabca7d20fbce8044caed64d9d5873113` |

| 项目 | 当前证据 | 下一轮需要区分的现象 |
| --- | --- | --- |
| 显示 | `BUILD_ONLY`，BOE/Tianma 双 DSI 面板驱动和板专用 PHY 已产出 | 完成设备树和背光后，用两种面板各自的候选区分面板命令、链路训练和背光问题。[构建](../display/2026-11-20-linux-6.18.64-nt36532.md) |
| 触控 | `BUILD_ONLY`，同型号 6.12 Novatek SPI 驱动源码在隔离目录完成 6.18 ARM64 外部模块链接。存档确认 QUPv3 SE14、CS0、9.6 MHz、GPIO 56 复位及 GPIO 68 中断，两份固件均为 245760 字节，并有 `NVT` 末尾及合计为 `0xff` 的版本字节 | 先核对 GPIO 82 到面板类型的映射和固件加载失败回收。上机后用输入事件记录点按、滑动和四角，区分无 IRQ、固件失败和坐标变换问题 |
| CPU | `CODE_PRESENT`，SM8250 CPU 节点和参考配置 `CONFIG_QCOM_TSENS=y` 已取得 | 启动后记录实际在线核心、温度变化和短时负载退出结果 |
| GPU | `CODE_PRESENT`，SM8250 提供 Adreno 650 和 GMU 节点，两样本有同一套固件。历史 Android 图形库含 KGSL 接口 | 先验证节点、GMU 和渲染器。DRM/MSM 的硬件测试与现有 KGSL 用户态的 Android 测试分别记录 |
| USB | `CODE_PRESENT`，6.18 参考配置含 DWC3 gadget 和 FunctionFS。R226 参考有外设模式实测记录 | 先试固定 peripheral 和 USB 2.0 ADB，区分 USB 枚举、ADB 握手和高速 PHY / 角色切换 |
| Wi-Fi | `CODE_PRESENT`，6.18 参考产物包含 `ath11k_pci.ko`。R5 存档 CNSS 指向 RC0，GPIO 20 拉起 WLAN，RC0 `0x01c00000` 的 PERST 为 GPIO 79。存档明确禁用 RC1 `0x01c08000` | 先靶向 RC0 检查 PCIe 枚举，再验证匹配板级固件、扫描、连接和传输。参考 DTS 对 RC1 的唤醒引脚调整不能证明 Wi-Fi 在 RC1 |

触控阶段复编在 6.18.64 工作树应用同型号补丁的 `drivers/input/touchscreen/nt36523/` 四个源码文件，移植 Kconfig/Makefile 挂接并以 `CONFIG_TOUCHSCREEN_NT36523_SPI=m` 链接驱动对象。将四个源码文件复制到外部模块目录，以 `obj-m := nt36523_ts.o` 和 `nt36523_ts-y := nt36xxx.o nt36xxx_fw_update.o` 对同版本参考内核运行 `make M="$module_dir" O="$reference_out" ARCH=arm64 LLVM=-21 modules`。使用 `readelf -h` 确认 ELF64、AArch64，模块 SHA256 为 `a39ef3dbeadefa6c6e1af9f67d7afe2b51f66934abe3c3ab105d6acc5c0617c2`。这一版探针遇到固件加载失败会继续启用 IRQ，移除路径也缺少工作队列及缓冲区清理。先修复后再作为设备树启用候选。 [同型号 Novatek 补丁](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/patches/0002-input-touchscreen-add-nt36523-spi-pen.patch)

后续已将固件和 IRQ 门控移植到 6.18，并编译四种 USB2 加显示组合 DTB。[6.18 组合实验](../display/2026-11-20-tb371fc-linux618-display-touch.md)

## R5 WLAN 文件来源复核

用 `debugfs -R 'ls -p /firmware/wlan/qca_cld/qca6390' vendor.img` 确认该目录只有 WLAN 配置和 MAC 文件链接。`wlan_mac.bin` 链接到 `/mnt/vendor/persist/qca6390/wlan_mac.bin`，`/firmware/wlanmdsp.otaupdate` 链接到 Android 的 `/data/vendor/firmware/wlanmdsp.mbn`，镜像内 `/firmware_mnt` 只是空挂载点。此次复核限定于 R5 vendor 镜像，未取得活动固件分区或板级校准数据。

6.18.64 `ath11k` 的 QCA6390 hw2.0 路径是 `ath11k/QCA6390/hw2.0`，包括 `amss.bin`、`m3.bin` 和板文件查找。先用 RC0 枚举取得 PCI 设备与子系统标识，再核对 `board-2.bin` 匹配项和固件来源。MAC 文件链接只说明 R5 系统的 MAC 文件来源。Adreno 650 的 6.18 固件目录需要与 R5 中已有的 `a650_sqe.fw`、`a650_gmu.bin`、`a650_zap.mdt` 及分片一一对应。[Linux 6.18.64 ath11k](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/net/wireless/ath/ath11k?h=v6.18.64)、[DRM/MSM Adreno 固件表](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/gpu/drm/msm/adreno/a6xx_catalog.c?h=v6.18.64)
