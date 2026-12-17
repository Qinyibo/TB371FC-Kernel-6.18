# 88 · 后摄对焦资源释放与 Boot HAL 路径核查

2026-12-08 23:35–23:40（北京时间），`device-01`，A 槽，ACK 6.18.65 #15 与原生 UFS。Android 正常在线。boot/super 镜像身份沿用[报告 82](82-2026-12-08-VENUS-DMAHEAP-PERSISTENCE.md)，有效配置及工具链见[报告 85](85-2026-12-08-VENUS-RUNTIME-EFFICIENCY.md)。没有重启、刷写、解绑设备或写入启动成功标记。

## GT9772 后摄对焦

实机原模块仍暴露 `v4l-subdev26 tb371fc-rear-gt9772`，对应[双摄与自动对焦验收](69-2026-12-07-DUAL-CAMERA-AND-REAR-AF.md)的静态设备树驱动。ACK 的 subdev API 允许最后一个旧文件在设备解绑后关闭。原驱动在 remove 释放控制对象，随后设备资源也可在文件关闭前释放，新打开或在途控制与供电释放没有共同的终止状态。

[静态驱动](../../tools/camera/rear-focus/stock-ldoc7/tb371fc_gt9772_static.c)在解绑撤销 I²C 操作，复用正常关闭的镜头停放顺序，开启过的电源只关闭一次。V4L2 设备节点持有的引用延长控制对象生命周期，最后一个引用退出再释放状态。保持原设备树、校验、寄存器、焦距范围、供电电压和时序。成功路径正常使用原来的对焦控制。[ACK subdev 生命周期](https://raw.githubusercontent.com/aosp-mirror/kernel_common/c22205f6c5bc5c483d45ffd8d39340a505976a2a/include/media/v4l2-subdev.h#L879) · [ACK 视频节点引用](https://raw.githubusercontent.com/aosp-mirror/kernel_common/c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/media/v4l2-core/v4l2-dev.c#L165)

[宿主 ASan/UBSan](../../scripts/los23/host/test-tb371fc-peripheral-drivers.py)验证两个打开引用、部分关闭、解绑、解绑后控制拒绝、延迟关闭和最后一次释放。云机不可用，新源码尚未编译或部署到试验设备。受影响范围的实机验收为双摄、后摄对焦、预览/录像切换和正常关闭。镜头停放未在运行原模块的设备上强制触发。

## A 槽成功标记

`bootctl is-slot-marked-successful 0` 返回 `0`，`is-slot-bootable 0` 返回 `1`。只读查询时临时跟踪 Boot Control HIDL 1.1 服务的路径和 seek，不采集块设备内容。

```text
openat(..., "/dev/block/bootdevice/by-name", O_RDONLY|O_CLOEXEC|O_DIRECTORY) = 6
openat(..., "/dev/block/sde", O_RDWR) = 6
lseek(6, 4096, SEEK_SET) = 4096
lseek(6, 0, SEEK_END) = 2147483648
/dev/block/bootdevice -> /dev/block/tb371fc-ufshc
/dev/block/bootdevice/by-name/boot_a -> /dev/block/sde11
/dev/block/bootdevice/by-name/misc -> /dev/block/sda3
ro.boot.boot_devices=soc@0/1d84000.ufshc
```

实机 init.rc 第 576 行调度 `zygote-start`，该动作第 1140 行执行 `update_verifier`。第 581 行调度的 `early-boot` 在它之后，现有 Goodix 启动代码在此建立供应商兼容的 bootdevice 别名。后启动的 HAL 在该别名可用时能返回明确的 false，启动期 verifier 曾记录槽位查询失败。该顺序给出可验证的假设，仍缺 verifier 调用时路径真实存在性和 HAL 失败返回的早期证据。保持现有 FRP 和分区节点策略，首次候选测试需捕获当时的别名及实际 HAL 返回，再确认是否应将兼容别名提前。[AOSP init 启动顺序](https://android.googlesource.com/platform/system/core/%2B/refs/heads/main/rootdir/init.rc#531) · [历史异常与镜像](84-2026-12-08-UFS-STABILITY-AUDIT.md)
