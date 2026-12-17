> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# 无线交接（复核）· QCA6390 Wi-Fi 与蓝牙分开核对

文档 28 只是起点。本轮补查了板级 DT 补丁、Kconfig 片段、固件清单（只登记路径与哈希名、未打开载荷）、072 vendor 的 init/VINTF，以及 072 `getprop`。已核实的事实不变：诊断镜像上 Wi-Fi PCIe 扫描已通过。Android 关联、DHCP/IP、稳定性在指定与扩大检索的日志里仍然没有成功记录。

## 一、Wi-Fi

### 1. 已在真机上证明的部分

- 诊断启动两次（`evidence/qca6390/2026-11-28-oem-bdf-scan.txt` 第 12–18、26–32 行）以及 2026-11-28 触控组合启动（`outputs/tb371fc-m2-touch/run-visual-touch-host.log` 第 50、90–129 行）：
  - PCIe `0000:01:00.0`，ID `0x17cb:0x1101`，subsystem `0x17cb:0x0108`
  - `ath11k_pci` 识别 `qca6390 hw2.0`，MHI 上电成功
  - `chip_id 0x0`、`board_id 0xff`、`fw_version 0x10121492`
  - `iw scan` 退出码 0（29 / 23 / 28 个 BSS）
- 运行时固件路径为 `lib/firmware/ath11k/QCA6390/hw2.0/{amss.bin,board-2.bin,m3.bin}`（host.log 第 56–58 行；oem-bdf-scan 第 13、27 行）。同机 `bdwlan.elf` 的 SHA-256 `4e4cb97e7834b8840a328b70565de8996aeef9b6323226f70e90a567895c83ad` 与 `private-blobs/SHA256SUMS.txt` 第 65 行、文档 28 表格一致，这是已用于 `board-2.bin` 的那份板级 ELF。不要把清单里的 `firmware/qca6390/amss20.bin`（SHA256SUMS 第 37 行，哈希不同）直接当成文档 28 已加载的 `amss.bin`。

### 2. 只在树里存在、尚未被这次 Android 启动证明的部分

- **DT**：`patches/prototype/0003-arm64-dts-tb371fc-add-qca6390-pcie0-variant.patch` 新增 `sm8250-lenovo-tb371fc-qca6390.dtsi`：`qca6390-pmu`（`compatible = "qcom,qca6390-pmu"`）、`wlan-enable-gpios = <&tlmm 20>`、使能 `&pcie0` / `&pcie0_phy`，并在 `&pcieport0` 下声明 `wifi@0` / `compatible = "pci17cb,1101"`（补丁第 29–110 行）。诊断配置 `patches/diagnostic/0007-arm64-dts-qcom-enable-qca6390-in-tb371fc-kexec-profile.patch` 第 3–14 行写明：**只打开已审计的 WLAN PCIe 布线**，`#include "sm8250-lenovo-tb371fc-qca6390.dtsi"`。这与扫描成功的诊断镜像一致。
- **Kconfig**：`configs/tb371fc-linux618-pcie-wlan.config` 打开 `CONFIG_PCIE_QCOM=y`、`CONFIG_ATH11K=m`、`CONFIG_ATH11K_PCI=m`、`CONFIG_POWER_SEQUENCING_QCOM_WCN=y` 等。073 `kernel.config` 同样有 `CONFIG_ATH11K=m` / `CONFIG_ATH11K_PCI=m`（约第 3309–3311 行），但 073 `modules.sha256` **没有**打包 ath11k 模块。
- **Android HAL（072 vendor 树，用户态在跑 ≠ 已关联）**：
  - `etc/init/android.hardware.wifi@1.0-service.rc`：`vendor.wifi_hal_legacy` 提供 HIDL `android.hardware.wifi@1.0`–`@1.4::IWifi/default`
  - `etc/vintf/manifest/android.hardware.wifi@1.0-service.xml`：HIDL `IWifi` 1.4
  - `etc/init/android.hardware.wifi.supplicant-service.rc`：`wpa_supplicant` 声明 HIDL ISupplicant 1.0–1.3 与 `vendor.qti.hardware.wifi.supplicant`，但服务是 **`disabled` / `oneshot`**
  - `getprop.txt` 第 242 行 `init.svc.vendor.wifi_hal_legacy=running`，第 248 行 `init.svc.wificond=restarting`；**没有** `init.svc.wpa_supplicant`。因此 072 没有启动过一次关联尝试。
  - `getprop.txt` 第 784 行 `ro.odm.lenovo.wifiaddr=00:00:00:00:00:00`，只说明该属性未填，不能单独解释扫描已通过的诊断路径，但 Android 关联前应核对真实 MAC。

## 二、蓝牙（与 Wi-Fi 分开）

诊断成功扫描用的 DT **故意不含蓝牙**（见上，0007 补丁说明）。树里另有一份可选叠加，但没有 HCI 起来或扫描的真机日志。

- **DT（仅 opt-in 变体）**：`patches/peripherals/0002-arm64-dts-qcom-add-tb371fc-keyboard-bt-sdcc2-probes.patch` 第 62–103 行新增 `sm8250-lenovo-tb371fc-usb2-display-tianma-pcie-bt.dts`：在 `qca6390-pmu` 上增加 `bt-enable-gpios = <&tlmm 21>`、`vreg_pmu_btcmx_0p85`，并使能 `&uart6` 子节点 `bluetooth { compatible = "qcom,qca6390-bt"; ... }`。传输是 **UART + 使能脚**，不是 Wi-Fi 那条 PCIe 数据通道。
- **Kconfig**：`configs/tb371fc-linux618-m2-modules.config` 第 7–11 行：`CONFIG_BT=y`、`CONFIG_BT_HCIUART=m`、`CONFIG_BT_HCIUART_SERDEV=y`、`CONFIG_BT_HCIUART_QCA=y`。073 `kernel.config` 也有 `CONFIG_BT_HCIUART_QCA=y`（第 1644 行），但 073 打包模块清单同样没有 hci_uart / btqca。
- **固件清单（只列名）**：`private-blobs/firmware/qca/` 下有 `hpbtfw10.tlv`、`hpnv10.bin`、`htbtfw10.tlv`、`htbtfw20.tlv`、`htnv10.bin`、`htnv20.bin`（SHA256SUMS 第 28–35 行）。072 `getprop.txt` 第 487、1052 行 `vendor.qcom.bluetooth.soc=hastings`，与 Hastings 系列 `htbtfw*` / `htnv*` 命名相符，**仍不是「已加载固件」的证明**。
- **Android HAL（树 + 072 进程，不是链路证明）**：
  - vendor `etc/init/android.hardware.bluetooth@1.0-service-qti.rc`：`vendor.bluetooth-1-0-qti`
  - `etc/vintf/manifest.xml` 约第 24–31 行：HIDL `android.hardware.bluetooth` `@1.0::IBluetoothHci/default`；另有 HIDL `android.hardware.bluetooth.audio` / `vendor.qti.hardware.bluetooth_audio` 2.0
  - `getprop.txt` 第 196 行该服务 `running`；`framework-and-egl.txt` 第 3 行还有 AIDL `IBluetoothAudioProviderFactory/sysbta`
- 指定日志、qca6390 摘录、触控组合 host 日志里都没有 `hci0`、`hci_uart` 或蓝牙扫描。

## 三、检索范围（第二轮）

`patches/prototype/0003`、`patches/diagnostic/0007`、`patches/peripherals/0002`；`configs/tb371fc-linux618-pcie-wlan.config`、`tb371fc-linux618-m2-modules.config`、073 `kernel.config`；`private-blobs/SHA256SUMS.txt` 与 `firmware/qca`、`firmware/qca6390` 文件名；文档 28、03、05、13；`evidence/qca6390/*.txt`；072 vendor init/VINTF 与 `getprop.txt`。未打开固件载荷。

**本报告结论：Android 下一轮无线应先在已证明的 ath11k PCIe 路径上拉起 `wpa_supplicant` 做关联与 DHCP，不要假设 072 已经试过。蓝牙不要跟这次扫描绑在一起；要先刷入/使用包含 `tianma-pcie-bt` 的 DT、打包 `BT_HCIUART_QCA` 模块，并按 Hastings 固件名投放 `htbtfw*`/`htnv*`，再查 `hci0`。**
