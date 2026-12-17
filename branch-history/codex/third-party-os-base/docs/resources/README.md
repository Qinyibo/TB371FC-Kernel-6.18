# TB371FC 私有输入

LOS 收尾使用 `tb371fc-q00028-los-full-v3.tar.zst`，保存在本机 `artifacts/resource-recovery-20261212/`。归档与内部清单分别由 [los-v3.sha256](los-v3.sha256) 和 [los-v3-manifest.sha256](los-v3-manifest.sha256) 固定。原 minimal 包、2721 项恢复包和 v2 只作历史输入。

在仓库根目录执行，BUNDLE_DIR 指向私有包所在目录，RESOURCE_ROOT 必须是尚不存在的目录。Linux 打包环境使用 root 恢复属主，Python 需要 zstandard。

```sh
read -r digest archive < docs/resources/los-v3.sha256
python3 scripts/third-party/resources/recover.py restore "$BUNDLE_DIR/$archive" "$digest" "$RESOURCE_ROOT"
```

本机回解核对了 2741 项，包括 vendor 树、基准 initramfs、busybox、DTBO 模板、board.dtb、WLAN、GPU、触控、蓝牙、ADSP、SLPI、Venus、Goodix、QS、相机 ABI、HAL、CrOS gralloc、传感器程序及 Codec2。恢复器拒绝路径越界、未知链接、未列出的文件、哈希或 Venus 段错误。包内不含 recovery 镜像、个人数据、完整 LOS system、内核源码或工具链。配置中的固件构建路径只作历史比对。

- `reference/ack61865` 保存本轮内核配置、Image 与 Module.symvers 哈希、12 个 vendor 模块和 KM64。只用于匹配的 ACK 输出。PS5169 由打包器从匹配内核源码构建。
- `reference/working-device` 的 32 位音频 HAL 为实机版 286ddb0b，另存 `reference/qs` 的 b4198e67 供对照。QS 固件为 a3f64160。公开头文件由 qs-aosp-pins.tsv 固定。
- `reference/codec2-sync` 使用 12 月 9 日持久化的 1b5ce456 组件。旧 cc24b1dd 仅留在历史包。Goodix TA 的运行来源仍为设备原有只读挂载，包内保留对照副本。

见 [LOS 打包说明](../../os/lineage/README.md) 和 [本轮报告](../validation/2026-12-12-los-v2.md)。

## 音频版本选择

v2 的树内 TFA 模块忽略 qs_group 和 tb371fc_probe_only。v3 仅替换该模块与 MODULE-SHA256SUMS。来源为本机回退 vendor_a（eff225ee）的 `lib/modules/snd-soc-tfa98xx.ko`，哈希 35d27942。此文件仅适用于已确认的 QS 设备。打包前以 `check-qs-codec.py` 核对完整哈希和 81 个符号 CRC。禁止混用 YC 资源。

历史实现参考 30541ca4d2a103cb478be5e661b4bedbce39e7a3 与 [四扬声器报告](../PORTING/63-2026-12-06-FOUR-QS-SPEAKERS-COLDBOOT-VERIFIED.md)。基于 oproskyrin/TB371FC-6.12 的 d157b92721fbeeab823f56a677b3593babf3afe6，MTP guard、0002、0004、locked overlay 之后缺少 single-amp 源码差异，four-seq 无法直接衔接，group 依赖 four-seq。本轮在冲突处停止，未启用诊断补丁。已归档同哈希的 guard 脚本作为追溯输入。QS codec 与 KM64 仍依赖私有二进制。
