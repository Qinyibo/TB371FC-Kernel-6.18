# TB371FC SDCC2 卡检测、供电和时序证据 · 2026-11-20

板级输入为 [同型号两个合并树](2026-11-20-storage-rails.md)。厂商 4.19 同型号 `sdhci-msm` 在 `cd-gpios` 未设置 `OF_GPIO_ACTIVE_LOW` 时选择 `MMC_CAP2_CD_ACTIVE_HIGH`。两份树均为 GPIO14、flags 0。启用厂商 BH201 路径时，GPIO75 初始为低，redriver 通电时驱动为高。该 SD 信号调理器与 R226 文档中的 USB PS5169 分属不同链路。[4.19 来源](https://github.com/smith-dog/kernel-tb371fc/blob/c3df39c507c11eebb124224bd34e3ab701b6d1f3/drivers/mmc/host/sdhci-msm.c)

| SDCC2 属性 | 两份合并树的板级值 |
| --- | --- |
| `mmc@8804000` | 4 位总线 |
| 电源 | VMMC 为 PMIC C L9，VQMMC 为 PMIC C L6 |
| 卡检测 / redriver | TLMM 14 / TLMM 75，均为高有效 |
| CLK/CMD/DATA | 默认 16 mA，睡眠 2 mA。CLK 禁用偏置，CMD/DATA 上拉 |
| GPIO14 pinctrl | GPIO 功能、上拉、2 mA |

R226 v2 报告在一张确认过的卡上通过 150 MHz SDR104 读写检查。其 clock patch 只在 GCC SDCC2 表加入 GPLL0 的 600 MHz / 4 项。其预挂载驱动先通过 SDR50 / 100 MHz，再切 150 MHz。原 1.8 V I/O pad patch 明确假定厂商内核 kexec 后已处于 1.8 V，冷启动的调压顺序仍需验证。Linux 6.18.64 参考表仍缺 150 MHz，需同时核对 OPP 与时钟选择。保留 R226 的单卡验证边界和 202 MHz 待验证状态。[R226 运行记录](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/r226/README.md) · [R226 GCC 补丁](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/r226/mainline-port/patches/mmc-r223-gcc-sm8250-sdcc2-150mhz.patch) · [6.12 redriver 补丁](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/patches/0014-mmc-sdhci-msm-add-redriver-power-gpio.patch)

## Linux 6.18.64 编译验证

在应用前三份平台补丁的 Linux `fd7cfd39c88596fec816639ad83cbf3e9d316372` 工作树中，依次应用：

| 补丁 | SHA256 |
| --- | --- |
| [0004 · redriver GPIO binding](../../patches/platform/0004-dt-bindings-mmc-qcom-add-sd-redriver-power-gpio.patch) | `ce2eb85b2d2180b0742fe77c96a94bf7973ad3e49e01fddfe23d19fc86363de0` |
| [0005 · Qualcomm SDHCI 驱动时序](../../patches/platform/0005-mmc-sdhci-msm-sequence-optional-sd-redriver.patch) | `8703e0e43374c72e1ad09dc791ef839fcf790199fe762dff5e2592a57274918b` |
| [0006 · TB371FC 供电与 pinctrl](../../patches/platform/0006-arm64-dts-qcom-record-tb371fc-sdcc2-topology.patch) | `2ff39453e75f7a16de071dccde049af537160c090d3354940c123b16973e4d4a` |

驱动按 6.18 `gpiod_set_value_cansleep()` 的整数结果判定成功。GPIO 或供电请求失败进入已有 `BUS_FAIL` 路径，BUS_ON 失败时撤回 redriver 通电，驱动清理时置低。未声明 GPIO 的板仍使用原有供电顺序。构建验证使用 Clang/LLD 21.1.8。

```sh
out="$(realpath -m out-sdcc2)"
make O="$out" ARCH=arm64 LLVM=-21 defconfig
make O="$out" ARCH=arm64 LLVM=-21 -j6 \
  KCFLAGS="-fdebug-prefix-map=$out=/tb371fc-build" \
  drivers/mmc/host/sdhci-msm.o qcom/sm8250-lenovo-tb371fc.dtb
python3 /path/to/TB371FC-Kernel-Evolution/scripts/test-sdcc2-redriver.py \
  --cc clang-21 drivers/mmc/host/sdhci-msm.c
```

两个空输出目录的 `.config` 和 DTB 逐字节一致。固定 DWARF 路径后，两个 `sdhci-msm.o` 也逐字节一致。读取 DTB 核查供电、GPIO 极性和默认/睡眠 pinctrl。对实际源码中 IRQ 的电源处理区块，用主机 C mock 覆盖无 GPIO、正常上下电、GPIO 和供电失败的 9 种情况。补丁正反应用与 `checkpatch.pl` 均通过。

| 产物 | SHA256 |
| --- | --- |
| `.config` | `cd23512ce368bb6b19707ba0a7977ee371b0d04ea300c59bae4ddde73afbac16` |
| `sdhci-msm.o` | `d7448115ac34d1dca0eb6acc4cf660f815e864126b57ab090991891f6ade3c52` |
| `sm8250-lenovo-tb371fc.dtb` | `ad226ebc061a2b7c7d6d96854d46be6bd783bf438a54cfa01fde8e024e083a67` |

验证等级为 `BUILD_ONLY`。当前设备树继承 SDCC2 禁用状态。仍需验证冷启动时的 I/O 电压、插拔、只读访问和恢复，再决定高频测试组合。
