# TB371FC 内存启动诊断实验

**结果为 `BUILD_ONLY`。** 实验先验证 Android 16 ACK 内核入口和 USB 取日志，再验证 UFS 枚举。诊断 initramfs 从内存运行，通过 USB CDC ACM 输出 `TB371FC-ACK16-DIAG`、内核版本、在线 CPU 和存储枚举摘要。正式 Android 用户空间与 ADB 在后续组合中验证。

## 启动封装

使用锁定的 AOSP `tools/mkbootimg@167f905b0c2bf311fedb039e8b30840176750ae8`。R5 存档的 boot v2 使用 4096 B 页，kernel 和 ramdisk 的地址字段为 `0x8000` 与 `0x1000000`，tags 与 DTB 为 `0x100` 和 `0x1f00000`。诊断包保留这些字段以及 OS 头部版本 11.0.0、补丁月份 2024-02。头部字段的匹配用于离线校验，实际加载地址由启动器决定。

R5 存档内核为 50,892,816 B 的原始 ARM64 Image，诊断包沿用原始 ARM64 载荷形式。内嵌 DTB 为实验变体的独立设备树。R5 的旧 DTBO 与新树无法合并，当前尚未验证 TB371FC 的 ABL 对 `fastboot boot` 的支持以及它是否会读取设备上现有的 DTBO。 [旧 DTBO 复现](2026-11-20-ack16-tb371fc-usb2.md#启动路径检查)

诊断依赖使用 Ubuntu Noble Updates 已签名的 ARM64 索引下载的 `busybox-static 1:1.36.1-6ubuntu3.1`。deb SHA256 为 `d96535e0402c011e0ee43449799df2f4504d44b842e4f2b3a6cbc845508eaafc`。通过 `dpkg-deb -x` 得到静态 ARM64 二进制，SHA256 为 `52151e7f322f926b64049cdaa1410dc3ea6485525e0624b05813791c219ae933`。两个镜像在本机实验输出目录保存。

| 镜像 | 大小 | SHA256 |
| --- | ---: | --- |
| `tb371fc-ack16-usb2-diag.img` | 36,208,640 B | `0e3cd0a1572cd4294568d2f6e326079cf8559ee4250c0fc9e554da0299e58d77` |
| `tb371fc-ack16-usb2-ufs-diag.img` | 36,274,176 B | `b3ef3e13147d435901b037b7fa3e1fe2775907c7d4cdda6381c89c65de31e52e` |

先按[USB2 构建](2026-11-20-ack16-tb371fc-usb2.md)或[UFS 构建](2026-11-20-ack16-tb371fc-ufs-early.md)生成内核。封装命令的 `$kernel_out` 指所选内核的构建输出目录。

```sh
bash scripts/build-ack16-diagnostic.sh \
    "$kernel_out/arch/arm64/boot/Image" "$board_dtb" "$busybox" \
    "$kernel_out/usr/gen_init_cpio" "$mkbootimg_checkout" "$output_img"
python3 scripts/test-ack16-diagnostic-init.py scripts/ack16-diagnostic-init.sh
```

两份镜像各在两个路径封装并得到相同 SHA256。AOSP `unpack_bootimg.py` 解包后的 kernel、DTB、`/init`、BusyBox 均与原始输入逐字节相符，两个 initramfs 复用同一字节内容。使用宿主模拟挂载与设备节点检查三种情况。唯一主 UDC 时选择正确、串口暂时不可用时会重试，缺失或重名时诊断脚本保持运行并记录错误。本次复编的一致性验证覆盖诊断镜像封装，完整内核独立复编仍待后续。 [SHA256 清单](2026-11-20-ack16-tb371fc-diagnostic-boot.sha256) [核验日志](2026-11-20-ack16-tb371fc-diagnostic-boot.log)

## 授权后的观察顺序

1. 先用 USB2 对照镜像试一次内存临时启动。控制镜像的 UFS 主控和 PHY 为禁用。记录 bootloader 是否接受下载及启动、主机是否出现 USB 串口、串口是否出现诊断标记和 CPU 列表。
2. 对照通过后再申请启动 UFS 变体。核对相同的标记和 USB 状态，再比较内核日志及 `/proc/partitions`。此阶段只做 UFS 枚举，initramfs 的挂载限定在 proc、sysfs 和 configfs。
3. 下载或启动命令拒绝时保留报错并停止该测试。设备仍在 bootloader 时可正常重启，启动后无输出时可长按电源重启回当前已安装系统。两次试验均须取得明确授权。
