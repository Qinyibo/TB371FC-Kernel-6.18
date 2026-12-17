# Wi-Fi 回退

候选是独立 recovery，不覆盖 test-155/156 成功镜像。

1. 刷回成功基线的 recovery（test-156 recovery `056c5486...`，以当时采集目录里的原始镜像为准，不要用本仓库里不存在的文件代替）。
2. 成功镜像的 cmdline 必须仍含 `mem=4608M`、`console=ttyGS0`、`qcom_wdt.arm_at_probe=1`。
3. 如果只换了 DTB：恢复上一份 `board.dtb`，Image 与模块不动。
4. 如果只加了模块和固件：从 initramfs 去掉 `ath11k_pci.ko`、`ath11k.ko`、MHI/QRTR 模块和 `board-2.bin`，DTB 可以留下（没有驱动时 PCIe 枚举本身在 6.18.64 上没有导致不能回 Fastboot）。
5. 任何一轮结束都要能 `adb reboot bootloader` 或 CDC 触发回到 `HA1W0JA3` Fastboot。回不去就停，不要改看门狗，不要写 UFS。

不要用本候选替换 `review/offline-round1`。
