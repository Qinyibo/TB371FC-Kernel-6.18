# TB371FC 的 ACK 6.12 CPU 与温控构建探针

**结果为 `BUILD_ONLY`，覆盖驱动对象。** 在 ACK 6.12.96 的 USB2 + UFS 配置上增加 SM8250 EPSS、QFPROM 和 TSENS。在另一个输出目录生成了四个 AArch64 ELF 对象。已有的两份诊断镜像沿用先前配置，CPU 温控组合仍需链接和实机核对。 [USB2 + UFS 配置](2026-11-20-ack16-tb371fc-ufs-early.md)

SM8250 设备树已含八个 CPU、三个频率域、两组 TSENS 传感器和 CPU 温控映射。首轮沿用该树的阈值。CPU0 的 passive 阈值为 90 °C、95 °C，critical 阈值为 110 °C。短负载前先确认温度读数和频率域可用，并保留内核热控。真机 CPU 验收包含在线核心、温度与实际频率、短负载完成情况。

```sh
# 先复制 USB2 + UFS 配置到另一输出目录下的 .config。
scripts/config --file "$out/.config" \
    -e ARM_QCOM_CPUFREQ_HW -e NVMEM_QCOM_QFPROM -e QCOM_TSENS
make O="$out" ARCH=arm64 LLVM=-21 olddefconfig
make O="$out" ARCH=arm64 LLVM=-21 -j10 \
    drivers/cpufreq/qcom-cpufreq-hw.o drivers/nvmem/qfprom.o \
    drivers/thermal/qcom/tsens.o drivers/thermal/qcom/tsens-v2.o
```

| 文件 | SHA256 |
| --- | --- |
| `.config` | `63ce438480e2df1a5b9070d082c1634e77973ef31a4e86e1a841ae76f3b9c475` |
| `qcom-cpufreq-hw.o` | `347b2fb0fb4d7dcf496cfeb0acbc60541d773ffe8f1ac7f080ee8fdfeb694b35` |
| `qfprom.o` | `0f9b226968336c6e8b2b3b0c8609d8c2d30169757613565e332b9b019a983967` |
| `tsens.o` | `d03d2bc1aaa7bf99624802a8da12dc1076416862f59356bbd68af04a5a6ec284` |
| `tsens-v2.o` | `5f411225b2a5cb1b767d666c56079f61c93f06706946d63fddb33ef35db2abf7` |

后续完整构建可复用 [CPU 温控配置片段](../../configs/tb371fc-ack16-cpu-thermal.config)。
