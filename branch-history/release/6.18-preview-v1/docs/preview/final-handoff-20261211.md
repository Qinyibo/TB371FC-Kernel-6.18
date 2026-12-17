# TB371FC Linux 6.18 底层基线最终交接

日期：2026-12-11（北京时间）
发布基线：`release/6.18-preview-v1`
此前基线：`b9b5885a31526994b67a60d928121bfaa6da52c8`
本轮提交：`d4a7b23d846c85dab84b0e40794579b85d63e34f`

## 本轮收尾

- 在大小写敏感的 Linux 工作区审查了 Netfilter、TFA、Hall-lid、litmus 和 TB371FC Kconfig 修改。
- Netfilter、TFA 和 litmus 变更属于通用或格式性实验内容，未纳入正式基线。
- Hall-lid 保留为用户空间服务，正式源码位置为 `tools/sensors/tb371fc_hall_lid.c`，没有把 Android 用户空间程序放进内核目录。
- CTN730、Goodix、三颗相机相关模块默认配置为 `m`，保持可独立装载。
- 修正 `pack-bottom-layer.sh` 的 `WORK_DIR/out` 链接处理，并在标准 `Image` 输出缺少 `Image.gz` 时生成确定性的 gzip 输入。

## 构建证据

在原构建服务器的新目录 `/hy-tmp/repro-d4a7b23d-20261211-r3` 中使用本地已从 GitHub 推送的 `d4a7b23d` 源码快照完成隔离构建。服务器报告 `nproc=192`，本轮使用 `BUILD_JOBS=48`。固件目录单独 staging，`a650_sqe.fw` 使用 Q00028.1 正式哈希，未修改原始资源。

`build-preview.sh` 结果如下。

- `Image` SHA-256 `9d647b34c69aeb861e41fc79eaa9016814ff78a91773e6269a7868efc55ab7f7`
- UFS DTB SHA-256 `9b21a6dea31bd90b41d43d5d308b27ea1a80836f0f54ece53eb9b8cc77e3b12f`
- ordinary DTBO SHA-256 `880b3222322365e0c339fc17257bce36238bc5a98521bc85f422fac94b454fd7`
- 内核模块数量 1,364
- 完整内核输出清单见 `kernel-build.sha256`，模块 ABI 由同一轮 `Module.symvers` 生成

`pack-bottom-layer.sh` 结果如下。

- `boot_a.img` 45,637,632 字节，SHA-256 `93e9397f515e0dd910a99f01dc32fcd5aa2cf915f565ed89685fb9b2a685cdf5`
- `dtbo_a.img` 4,299,963 字节，SHA-256 `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
- 本轮在隔离目录使用 `SKIP_VENDOR=0` 完成完整打包，`vendor-ufs.raw` SHA-256 为 `62a83aef06d670699cd95c36bc7979795a368f1e048d570c01bb10ef67d1b040`，大小约 527 MiB。
- 打包日志确认普通 `boot_a`、`dtbo_a` 和实体 UFS ramdisk 产物生成，未写入 `recovery_a`

构建过程保留了既有 DTB phandle 警告和 modpost 无 CRC 警告。这些属于已知验证事项，不被本轮改动掩盖。

## 外部资源

闭源固件、vendor-pack、HAL 二进制、签名相关文件和完整镜像不进入 GitHub。原服务器生成了最小私有资源包 `tb371fc-q00028-minimal-restricted-resources.tar.zst`，387,273,977 字节，SHA-256 `a9882802788bb789b42b4087d2984edb1240d2c36419082e26209112f70d3f39`。来源、恢复路径、用途和 SHA-256 见 `recovered-resources.md`、`vendor-pack-audit.md`、`vendor-pack.files.sha256`、`embedded-firmware.sha256` 和 `firmware-variants-20261211.md`。

## 后续 ROM 复用

ColorOS、Android 17、LineageOS 或其他 ROM 将本仓库作为内核、模块、DTS/DTBO 和底层打包输入。ROM 工程自行提供 init、SELinux、VINTF、Camera/Audio/HAL、Codec2 用户空间和签名策略。可公开的 `android/c2-v4l2` 作为可选 Soong 输入，不构成底层内核构建依赖。

运行效率静态审计见 `performance-static-audit-20261211.md`。本次验证等级为 `BUILD_ONLY` 和 `PACKAGE_ONLY`。没有进行刷机或新的真机验证，生成的镜像不能被描述为本轮设备启动验证结果。
