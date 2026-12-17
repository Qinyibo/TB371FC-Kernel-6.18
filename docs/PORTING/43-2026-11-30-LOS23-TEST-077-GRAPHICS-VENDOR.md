# test-077 · 自动启动的图形 vendor

以 test-076 为对照。保留 Image、板级 DTB、cmdline、guard、模块、Android system 和诊断 data。新 recovery 只改变第二阶段镜像清单、vendor 样本以及两个 vendor 文件路径。内核分支及共享内存修复沿用 076。

## 离线校验

DeepSeek 图形包已在执行端只读挂载，`fsck.erofs` 成功。实机通过的修正版 Allocator、Mapper 和 Mesa 后缀版 EGL、GLES、Gallium 共五件逐一核对 SHA-256 与 SELinux 标签。镜像包含 `ro.hardware.egl=mesa` 和 `vendor.minigbm.debug=nocompression`。Composer 和 Allocator 保留 VINTF 实例，init 服务去掉 `disabled` 并保留 `oneshot`。开机自动启动、实际链接和出画待上机。

| 镜像 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `vendor-graphics-v1.raw` | 537059328 | `b87183fc868efcbc9f1a5080cc9f8e76cc684a51baa28635fd660149079f0aa0` |
| `tb371fc-android16-firststage.img` | 80596992 | `5d26d804145dd7beb82340f5eab48ecc569b29b0f0a59979f29eca15717d1c80` |

执行端 Recovery 在 `outputs/tb371fc-linux618-android16/local-test-077-graphics-vendor/`。图形 vendor 选择 TF 卡上的 `TB371FC-LOS23/vendor-graphics-v1.raw`，应以新文件写入、读回、卸载。刷写范围仍仅为同机 `recovery_a`。回退用 076 recovery 与卡上原 `vendor-074.raw`。

## 真机判据

先确认运行时 vendor 来源，保持空白诊断 data 中的 `persist.graphics.egl` 初值并观察实际选用的驱动。无图形 RAM bind mount 的条件下，验证 Composer／Allocator 自动注册，Mapper 正常加载，两种 `AHardwareBuffer` 分配通过，SurfaceFlinger 采用 Mesa FD650，DRM modifier 为线性 `0x0`，并保留物理屏结果。Android 框架继续独立验证 `sys.use_memfd` 属性及新 Zygote。
