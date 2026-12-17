# TB371FC 存档 UFS、microSD 与 UART 走线 · 2026-11-20

沿用 [R5 boot v2 和 DTBO 哈希](../android/2026-11-20-offline-image-audit.md)。用 Linux 6.18.64 构建出来的 `fdtoverlay`，将 boot DTB 的 Kona v2.1 分别与 DTBO 索引 2、7 合并。两次工具均正常退出。解析节点属性并解析 phandle 指向的实际调压器、pinmux 节点。

| 临时合并产物 | SHA256 |
| --- | --- |
| Kona v2.1 + DTBO 2 | `b78ffd73c0697bf9bf84c3e770220671b39f8715b319286c0c021bcc75868fab` |
| Kona v2.1 + DTBO 7 | `a77ede7ff3e92c4a2768c581aaa3a6b6c90708c8e67cd25b34862395053f227f` |

以下供电、pinmux 与 UART 属性在两份合并树逐项一致。Bootloader 实际选择的 overlay 仍需运行时证据。

| 部件 | 已读到的存档板级参数 |
| --- | --- |
| UFS host `ufshc@1d84000` | VCC → PM8150 L17（2,496,000–3,008,000 µV），VCCQ → PM8150 L6（1,200,000 µV），VCCQ2 → PM8150 S4（1,800,000–1,920,000 µV），三者均声明最大 800,000 µA |
| UFS PHY `ufsphy_mem@1d87000` | VDDA PHY → PM8150 L5（880,000 µV），VDDA PLL → PM8150 L9（1,200,000 µV） |
| UFS 时钟与复位 | 旧 `qcom,vccq-parent-supply` → C 芯片 SMPS8，`qcom,vddp-ref-clk-supply` → PM8150 L6，`vdd-hba-supply` → UFS PHY GDSC。两个复位状态均使用 `ufs_reset`，assert 为低，deassert 为高 |
| microSD `sdhci@8804000` | 4 位 `sdc2_clk/cmd/data`，卡检测 TLMM 14，电源控制 TLMM 75。card VDD → PMIC C L9，I/O VDD → PMIC C L6。consumer 属性请求 2.95–2.96 V / 1.808 或 2.96 V I/O |
| UART `serial0` | `qcom,qup_uart@988000` 使用 SE2，GPIO 117、118 |

Linux 6.18.64 的 `sm8250.dtsi` 已为 UFS host/PHY 提供 GDSC、时钟、复位控制器、互连和 IOMMU、双 lane；板级需要在对应 binding 补齐 supplies 和设备 reset。其 `pinctrl-sm8250.c` 的 GPIO group 180 为 `ufs_reset`。旧树的 SMPS8 电压投票和 L6 ref-clock 投票语义仍需对照驱动。microSD 的 GPIO75 通电顺序和卡检测极性需与同型号 R226 证据核对。

交叉参考 [6.12 同型号 DTS](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts)、[6.18.64 SM8250 DTSI](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/arch/arm64/boot/dts/qcom/sm8250.dtsi?h=v6.18.64)与 [6.18.64 SM8250 pinctrl](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/pinctrl/qcom/pinctrl-sm8250.c?h=v6.18.64)。

## 旧 UFS ref-clock 与上游驱动

4.19 同型号 Qualcomm UFS 驱动为 `qcom,vddp-ref-clk` 单独启用 1.2 V 调压器，并于 link off 或 Hibern8 调整电源与负载。归档 DT 指向 PM8150 L6，和 VCCQ 共用该路调压器。另一项 `qcom,vccq-parent` 给 PMIC C SMPS8 提交负载请求，旧 DT 给出最大 210,000 µA。

6.18.64 Qualcomm 驱动的 ref-clock 开关控制 `REG_UFS_CFG1` 位。板级补丁通过 VCCQ 与 RPMh 依赖描述 L6 和 SMPS8，实际 ref-clock 时序和低功耗负载投票需要独立验证。启动依赖还包括早期 host/PHY 驱动和目标 ROM 的文件系统。参见 [4.19 UFS 驱动](https://github.com/smith-dog/kernel-tb371fc/blob/c3df39c507c11eebb124224bd34e3ab701b6d1f3/drivers/scsi/ufs/ufs-qcom.c)、[6.18.64 UFS 驱动](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tree/drivers/ufs/host/ufs-qcom.c?h=v6.18.64)和[首阶段存储要求](../android/2026-11-20-ack-build-inputs-boot-storage.md)。
