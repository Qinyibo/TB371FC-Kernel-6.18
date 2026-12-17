# Codex 交接 · Wi-Fi

## 0. 不要做的事

不要刷成功基线本身。复制 test-156 recovery 后再改副本。保留 `mem=4608M`。不要动触控、背光、XBL/ABL/TZ。不要关 IOMMU。不要提交固件二进制。

## 1. 在当前桌面上只读分类

设备进到桌面后：

```sh
adb -s TB371FC-LINUX618-DIAG shell 'sh /data/local/tmp/classify-wifi.sh /data/local/tmp/tb371fc-wifi-class.txt'
adb pull /data/local/tmp/tb371fc-wifi-class.txt
```

脚本在本目录 `scripts/classify-wifi.sh`。它不加载模块。把 `class=` 记到实验记录。

同时抄下：

```sh
adb shell 'tr " " "\n" </proc/cmdline | grep -E "^(mem=|clk_ignore_unused|cpuidle.off)"'
adb shell 'uname -r; cat /proc/version'
```

`uname -r` 不是 `6.18.65-tb371fc-android16-firststage` 就停。

## 2. 按类行动

| class | 下一包只改什么 |
|---|---|
| A | 把 `PATCHSET/sm8250-lenovo-tb371fc-qca6390.dtsi` 放进 ACK `arch/arm64/boot/dts/qcom/`，用 0001 或 snippet 包含它。`ACK_SRC=... bash BUILD.sh` 必须先看到标签。重编 **DTB only**。Image 不动 |
| B | DTB 已有设备但 driver 为空：把与该 Image `Module.symvers` 匹配的 `ath11k.ko` `ath11k_pci.ko` `mhi.ko` `qrtr.ko` `qrtr-mhi.ko` 打进 initramfs。核对 `modinfo vermagic`。不要重编无关模块 |
| C | 只放回记录过哈希的 `board-2.bin` / `amss.bin` / `m3.bin` 到 initramfs 的 `lib/firmware/ath11k/QCA6390/hw2.0/`。哈希见 `EVIDENCE.md` |
| D | 抓完整 ath11k/mhi/qrtr dmesg 再回来。不要改 GPIO |
| E | 内核扫描若已由 `TB371FC_WIFI_IW_SCAN=1` 证明：查 `ps -A | grep wpa`、`logcat -d -s wpa_supplicant wificond WifiService`、`dmesg | grep avc`。不要改 DTS |
| F/G | 单独一轮，只做获准 AP 的关联或 DHCP。先低功率、短时 |

## 3. 打包约束

- 新 recovery 文件名带 `wifi-` 前缀，不要覆盖 `test-156` 镜像。
- cmdline 从成功镜像原文复制，只允许 DTB/模块变化。禁止顺手删 `cpuidle.off` 或 `mem=`。
- 编完记录 Image、DTB、cmdline 的 SHA-256。DTB 用 `fdtdump` 或 `dtc -I dtb` 确认存在 `pci17cb,1101` 且 `gpio-reserved-ranges` 仍是 `<28 4>`（若成功 DTB 本来就有这一组）。

## 4. 通过 / 失败

通过类 A→E 的内核段：`iw` BSS>0，八核仍在，`mem=` 仍是 4608M，能回 Fastboot。

失败：保留 CDC 最后 200 行和 `class` 文件。出现 SMMU fault 时把 IOVA 和前后 30 行 dmesg 存下来，停止。不要加 `iommu.passthrough`。
