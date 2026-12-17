# TB371FC Linux 6.18 内存启动诊断

这组实验先观察 6.18 的内核入口和 USB2 串口，再单独观察 UFS 枚举。两份候选使用同一个 ARM64 `Image` 和同一个 BusyBox initramfs。离线反编译确认，两个 DTB 只差 UFS 控制器和 PHY 的 `status`。两份均把 DWC3 固定为 USB2 peripheral，保持 SD 控制器禁用。initramfs 只挂载 proc、sysfs 和 configfs，启用 UFS 的变体只输出分区枚举和驱动日志。

## R5 对照与启动条件

- R5 的 boot v2 为 100,663,296 B，SHA256 `9cce59f34b1c67cfbfbd0fbc4b8947788d9520e35580f50ca9bfd4fb6e341a21`。4096 B 页，kernel、ramdisk、tags、DTB 地址字段依次为 `0x8000`、`0x1000000`、`0x100`、`0x1f00000`。诊断沿用这些字段和头部 OS 版本。R5 的 50,892,816 B 原始 ARM64 Image 已跨过头部所声明的 ramdisk 地址，以实际 bootloader 安排为准。参考 [AOSP boot v2 头部](https://source.android.com/docs/core/architecture/bootloader/boot-image-header)和 [Linux arm64 启动约定](https://docs.kernel.org/arch/arm64/booting.html)。
- 诊断保留独立 DTB 的 Kona v2.1 设备选择字段。用 R5 同一存档的独立 DTBO `d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17` 复测。条目 2、7 在两种带 `__symbols__` 的 6.18 DTB 上都得到 `FDT_ERR_NOTFOUND`。这说明套用旧 overlay 的离线路径不成立。真机需观察 ABL 是否接受 `fastboot boot`，以及它是否从存储读取 DTBO。
- 诊断命令行使用 `console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect efi=noruntime`。关闭 RAID 自动组装、EFI 运行时、模块加载及持久崩溃日志。R5 ramdisk、Android 专用启动参数和 vendor 模块留在 Android 集成阶段复核。

## 复现构建

在独立的 Linux `6.18.64` 工作树固定 `fd7cfd39c88596fec816639ad83cbf3e9d316372`。用 Clang 21 工具链，按顺序应用平台和诊断补丁。`$source`、`$project`、`$out` 是绝对路径。

```bash
for patch in "$project"/patches/platform/*.patch "$project"/patches/diagnostic/*.patch; do
    git -C "$source" apply --whitespace=error-all "$patch"
done
export ARCH=arm64 LLVM=-21 LOCALVERSION=
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP="$(git -C "$source" show -s --format=%cD HEAD)"
make -C "$source" O="$out" defconfig
(
    cd "$out"
    "$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" \
        "$project/configs/tb371fc-linux618-diagnostic.config"
)
make -C "$source" O="$out" olddefconfig
make -C "$source" O="$out" -j"$(nproc)" Image \
    qcom/sm8250-lenovo-tb371fc-usb2.dtb qcom/sm8250-lenovo-tb371fc-usb2-ufs.dtb
```

设备树和封装沿用私有实验库 `exp/android16-6.12` 的诊断实现，USB2 和 UFS 设备树源自该分支 `patches/android/0002` 和 `0003`，封装与 initramfs 源自 `3a12bad`。本线使用锁定的 AOSP `tools/mkbootimg@167f905b0c2bf311fedb039e8b30840176750ae8` 和 Ubuntu Noble Updates 已签名 ARM64 索引中的 `busybox-static 1:1.36.1-6ubuntu3.1`。deb 的 SHA256 为 `d96535e0402c011e0ee43449799df2f4504d44b842e4f2b3a6cbc845508eaafc`，其中 ELF 的 SHA256 为 `52151e7f322f926b64049cdaa1410dc3ea6485525e0624b05813791c219ae933`。

```bash
for profile in usb2 usb2-ufs; do
    bash "$project/scripts/build-tb371fc-linux618-diagnostic.sh" \
        "$out/arch/arm64/boot/Image" \
        "$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-$profile.dtb" \
        "$busybox" "$out/usr/gen_init_cpio" "$mkbootimg_checkout" \
        "$artifact_dir/tb371fc-linux618-$profile-diag.img"
done
python3 "$project/scripts/test-tb371fc-linux618-diagnostic-init.py" \
    "$project/scripts/tb371fc-linux618-diagnostic-init.sh"
```

## 离线验证

Clang 和 LLD 21.1.8 编译出 `6.18.64-tb371fc-diag`。两份 `.config` 与两组 DTB 在独立输出目录逐字节一致。两个包分别封装两次，结果一致。AOSP 工具解包后，`Image`、DTB、`/init` 和 BusyBox 都与输入逐字节一致。宿主模拟覆盖唯一主 UDC、串口重试、找不到 UDC 和多 UDC。完整 `Image` 的独立复编一致性尚待验证。[SHA256](2026-11-20-tb371fc-linux618-diagnostic.sha256) · [离线记录](2026-11-20-tb371fc-linux618-diagnostic.log)

| 诊断镜像 | 大小 | SHA256 |
| --- | ---: | --- |
| `tb371fc-linux618-usb2-diag.img` | 72,089,600 B | `645e8e120902fc55d07062e66201e753485fa89d8509b74a2eaeacf407bab165` |
| `tb371fc-linux618-usb2-ufs-diag.img` | 72,089,600 B | `4af5f1ca94316dcf8ce4155a2b52050105f9851387bc2924297c6044c57d2766` |

诊断 ARM64 `Image` 的有效运行大小为 `0x4580000`，`text_offset` 为 `0x0`。R5 原始 Image 的字段为 `0x3a3d000` 和 `0x80000`。6.18 包低于现有 100,663,296 B 启动分区大小，实际 ABL 加载限制仍以真机结果为准。

## 真机验收顺序

1. 获得本次明确授权后，核对 Fastboot 中设备为 `spinel`，只对 USB2 镜像执行一次 `fastboot boot`。记录下载和启动的完整返回。接受启动后等待主机出现 CDC ACM 串口，采集 `TB371FC-LINUX618-DIAG`、内核版本、在线 CPU、分区列表及结尾标记。此变体预期屏幕维持黑屏，USB CDC ACM 串口为实验观测入口。
2. bootloader 拒绝时记录原始错误并停止尝试。若接受但没有串口，分别记录重启后 USB 枚举状态及等待时长，启动和 USB 两个环节都保留为待定位。仍在 Fastboot 时可重启，已离开 Fastboot 且无响应时可长按电源回 R5。任何刷写、切槽或更改 DTBO 需另行授权。
3. USB2 对照通过后，单独授权启动 UFS 变体。对照同一串口指标，追加检查 UFS host/PHY 驱动日志与 `/proc/partitions`。保留实际记录以区分 UFS 识别、Android 首阶段和 Android ADB。

## 2026-11-20 USB2 实机尝试

用户授权一次内存启动。设备在 bootloader 模式，产品 `spinel`、已解锁、当前 A 槽。SHA256 `645e8e120902fc55d07062e66201e753485fa89d8509b74a2eaeacf407bab165` 的 USB2 镜像传输成功，`boot` 随后返回 `FAILED (remote: 'unknown command')`。本轮验证到引导程序拒绝命令为止，6.18 内核入口和 USB 串口仍待实测。未调用刷写、擦除或切槽。随后用 `fastboot reboot` 回到 R5，ADB 复核 `sys.boot_completed=1`、`OPD2413_16.0.0.210(CN01)`、`4.19.325-perf+ #50` 和 `_a`。[验证记录](2026-11-20-tb371fc-linux618-diagnostic.log)

## 后续启动路径

- R5 #50 的精确归档 `.config` SHA256 `4dcaebca4ccca59c5172b4e6c573bea22ed5b039a1cb8eab0fa45ff39bc6bf52` 与发布清单一致，`CONFIG_KEXEC` 未启用。用现有运行中的 R5 作 kexec 第一阶段的方案无法直接使用。[R108 构建溯源](https://github.com/Qinyibo/TB371FC-Kernel-Modernization/blob/ce77dff2d8c71667e0dad4e5bef5656c88d16842/K0-PROVENANCE.md)
- 同型号参考 R226 已实测由独立 `recovery_b` 的第一阶段读 microSD、校验哈希并用 kexec 启动 Linux 6.12。该作者记录指出需用对应设备的原始 recovery 与 vbmeta，其回退文件与自己的固件配套。后续优先在电脑上复核此启动链，先确保有本机精确的 recovery 和相应 vbmeta 备份，再单独审查第一阶段和待授权写入面。[R226 实测](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/r226/README.md)、[同型号安装与回退](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/docs/INSTALL_CURRENT.md)
- 已从本次 USB2 包解包并保存本地 kexec 输入 `Image`、`board.dtb`、`initramfs.cpio.gz` 与 `cmdline`。前 3 项 SHA256 与 AOSP 解包证据一致，`cmdline` 按上文内容保存一行。此组输入需在经过验证的第一阶段里加载，运行覆盖仍为 `BUILD_ONLY`。

已完成 R108 recovery 第一阶段的最小加载检查镜像。实测并验证回退备份之前，验证等级维持 `BUILD_ONLY`。[第一阶段记录](2026-11-20-tb371fc-r108-recovery-load-check.md)
