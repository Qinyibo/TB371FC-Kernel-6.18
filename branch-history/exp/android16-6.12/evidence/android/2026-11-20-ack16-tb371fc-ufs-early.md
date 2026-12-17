# TB371FC 的 ACK 6.12 早期 UFS 实验

**结果为 `BUILD_ONLY`。** 在固定 USB2 外设模式的对照上增加 UFS 主控和 PHY，并构建了新的 ARM64 内核与 DTB，用于分开判断内核启动、USB 取日志和 UFS 枚举。首轮存储验证只观察控制器、链路和分区是否出现。Android 首阶段挂载、AVB 和 `/data` 解密继续按最终 ROM 与厂商分区组合确认。 [USB2 对照](2026-11-20-ack16-tb371fc-usb2.md) [首阶段要求](2026-11-20-ack-build-inputs-boot-storage.md)

## 设备树与内建驱动

- 新 DTB 继承 USB2 对照的完整板级描述。解析两份二进制，确认节点列表完全一致，只有 `/soc@0/ufshc@1d84000` 与 `/soc@0/phy@1d87000` 的 `status` 从 `disabled` 变为 `okay`。同次构建的 USB2 对照 DTB 与此前产物字节一致。
- 两份 R5 存档的 VCC、VCCQ、VCCQ2、PHY 两路供电和 GPIO 180 复位继续由平台 `0003` 提供。ACK 6.12 使用 `REG_UFS_CFG1` 控制 device ref-clock，L6 跟随 VCCQ。旧 4.19 的单独负载投票和 Link/Hibern8 行为仍待实机确认。 [板级供电证据](../dtb/2026-11-20-storage-rails.md)
- ACK 6.12 将 UFS QMP PHY 和 Qualcomm 主控内建，其他 QMP 子驱动保持未选。已启用 GPT、DM Verity、DM Default Key、ext4、F2FS、EROFS 和文件加密。
- SM8250 UFS 节点没有 `ice` 地址段或 `qcom,ice` 引用。ACK 的 `of_qcom_ice_get()` 在这种配置返回空指针，`ufs_qcom_ice_init()` 允许主控继续初始化并跳过加密能力启用。实际存储硬件和现有 Android 数据的加密模式仍需分别核对。

## 复编

使用 [USB2 实验](2026-11-20-ack16-tb371fc-usb2.md) 同一 ACK 源码、板级补丁、Clang/LLD 和宿主依赖。保留原输出目录，在 USB2 补丁之后应用 [UFS 变体补丁](../../patches/android/0003-arm64-dts-qcom-enable-ufs-in-tb371fc-usb2-experiment.patch)。

```sh
git apply "$project"/patches/android/0003-*.patch
make O="$out" ARCH=arm64 LLVM=-21 LOCALVERSION=-tb371fc-usb2-ufs gki_defconfig
(
    cd "$out"
    "$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" \
        "$project/configs/tb371fc-ack16-usb2.config" \
        "$project/configs/tb371fc-ack16-ufs-early.config"
)
make O="$out" ARCH=arm64 LLVM=-21 LOCALVERSION=-tb371fc-usb2-ufs olddefconfig
make O="$out" ARCH=arm64 LLVM=-21 LOCALVERSION=-tb371fc-usb2-ufs -j16 \
    Image.gz qcom/sm8250-lenovo-tb371fc-usb2.dtb \
    qcom/sm8250-lenovo-tb371fc-usb2-ufs.dtb
```

| 文件 | SHA256 |
| --- | --- |
| `.config` | `48e05861604608e720ac87419012aa16c5422e606559756b599e7894679ca3d5` |
| `Image.gz` | `9f4856febcf87b82844ebfbd9a66b34c0c1252311815a9c378fdc01c288b6184` |
| 未压缩 `Image` | `f4e72ca21365a75cf2ad48844f2bcf0373f2081186c059d63e2dac1526f55018` |
| `sm8250-lenovo-tb371fc-usb2-ufs.dtb` | `58e385c7271d2653e73dff93ad758fa47c4e9cb3f12b4d6959b5fff982d98149` |
| UFS 设备树补丁 | `25549e27b6bb0282b8f2ecc022e76a1eb4e6a5c641d8023c7289c7a4df1695c3` |

GZIP 与 AArch64 ELF 检查通过，内核符号表含 `ufs_qcom_probe`、`qmp_ufs_probe`、`ufshcd_init` 和 DWC3。内核 release 为 `6.12.96-4k-tb371fc-usb2-ufs-g14d405822690-dirty`。 [核验日志](2026-11-20-ack16-tb371fc-ufs-early.log)

## 旧厂商模块实际 CRC 对比

使用同次构建的 `vmlinux.symvers`（17,643 项导出，SHA256 `ea5000ed1d88d4e9b1fdf2de93d1b9531b08cb7801ceb56dac54a4184d69c423`）比较 R5 的八个 4.19 模块。从 `__versions` 提取的 429 个不同导入中，268 个在此内核本体中同名，161 个未匹配。268 个同名项的 CRC 均不同。此比对结合模块的 4.19 vermagic，支持为实际使用的模块重编或替换。构建符号表覆盖内核本体，目标组合的完整模块集需另行核对。 [旧模块取证](2026-11-20-legacy-module-abi.md)
