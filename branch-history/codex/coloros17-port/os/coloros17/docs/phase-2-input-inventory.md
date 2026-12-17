# ColorOS 17 第二阶段输入清单

该清单把目标 OTA 的可审计输入和 TB371FC 的权威实现分开。当前仅完成离线审计，状态为 `BUILD_ONLY`。

| 输入 | 目标来源 | TB371FC 权威来源 | 状态 |
| --- | --- | --- | --- |
| Android 17 framework | system EROFS，SDK 37 | `os/coloros17/framework/` | 待提取兼容差异 |
| Oplus system manifest | system `/system/etc/vintf/manifest.xml` | `os/coloros17/vintf/` | 待逐 HAL 核对 |
| Vendor manifest | vendor `/etc/vintf/manifest_sun.xml` | `os/lineage/` 与 `private-blobs` | 仅作参考 |
| first-stage fstab | vendor_boot ramdisk `first_stage_ramdisk/fstab.qcom` | TB371FC 物理 UFS fstab | 必须重写 |
| GPU/display | 目标 SM8750 vendor 服务 | TB371FC Mesa FD650、DRM/KGSL | 不复用二进制 |
| Media/Codec2 | 目标 QTI C2 服务 | TB371FC Venus 与 1b5ce456 运行库 | 适配接口 |
| Audio | 目标 QTI/Oplus audio 服务 | TB371FC QS TFA98xx 已验证组合 | 复用底座 |
| Camera | 目标 SM8750 camera provider | TB371FC S5K4H7、HI1339、GT9772 | 复用底座 |
| Sensors | 目标 Oplus sensor 与 QTI multihal | TB371FC 传感器实现 | 逐项替换 |
| Security | Gatekeeper、KeyMint、QSEECom | TB371FC Goodix/QSEECom/TEE 输入 | 逐项核对 |
| SELinux | system platform policy、vendor policy | TB371FC 已验证上下文和服务策略 | 重新合并 |
| Oplus overlays | system/product/my_* overlay | TB371FC product 组合 | 只选择性移植 |

## 进入正式构建前的门槛

1. 目标 system/framework 文件的来源、哈希和覆盖范围固定。
2. 每个被保留的 Oplus HAL 都有 TB371FC 实现或明确的兼容层。
3. fstab、VINTF、SELinux 和服务 rc 已按 TB371FC UFS、设备树和硬件模块重建。
4. 构建器能拒绝 `SM8750`、`ossi` 和目标包专属分区进入 TB371FC 镜像。
5. 候选镜像完成离线审计后，才进入用户授权的实机测试流程。
