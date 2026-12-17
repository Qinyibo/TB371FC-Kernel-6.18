# 驱动依赖

此图记录分析顺序和依赖候选。每条板级连接仍需用同型号 DTB、DTS 或运行证据确认。

```mermaid
flowchart TD
  power["PMIC / RPMh / 电源与时钟"] --> soc["SM8250 互连 / IOMMU / QUPv3"]
  soc --> dpu["DPU / 双 DSI / DSC"]
  dpu --> panel["NT36532 面板"]
  power --> backlight["双 KTZ8866 / LCD bias"]
  backlight --> panel
  panel --> touch["Novatek SPI 触控 / 面板复位和固件"]
  soc --> gpu["GPU / GMU / Android 图形 HAL"]
  soc --> wlan["PCIe / UART / QCA6390"]
  soc --> adsp["ADSP / LPASS / Q6AFE"]
  adsp --> tdm["TDM / ASoC machine driver"]
  tdm --> amps["四路 TFA9894 / DSP 保护"]
  adsp --> mic["SoundWire / WCD938x"]
  soc --> media["CAMSS / Venus"]
  boot["boot / DTB / DTBO / vendor ABI"] --> android["VINTF / Android 启动和 HAL"]
```
