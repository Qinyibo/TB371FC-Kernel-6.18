# LineageOS 适配层

这是当前唯一有完整 Android 16/UFS 实机记录的参考适配层。通用内核、DT、固件和 `android/` 共用层由上级目录提供。此目录只放 LineageOS 的 init、fstab、VINTF、SELinux、HAL、Vendor 覆盖和打包配置。

参考入口仍是 `scripts/los23/native/pack-ack618-ufs-cloud.sh`，但构建输入由通用底座、`private-blobs/` 和本目录的验证脚本分别管理。该入口只生成 `boot_a.img`、`dtbo_a.img` 和 `vendor-ufs.raw`，不会写入设备。

构建前执行以下检查。

```sh
python3 scripts/third-party/resources/verify-third-party-inputs.py .
python3 scripts/los23/reference/verify-package.py /path/to/package
```

矩池云上已验证的参考包包括 baseline 和 QS 两个变体。baseline 因主机 `mkfs.erofs` 选项兼容性失败而未作为候选，QS 变体完成了普通启动三件套打包。Venus 变体在补齐分段固件后也已完成重新打包。它们都必须在实机刷写前再次核对构建来源、SHA256 和设备槽位。
