# TB371FC Linux 6.18 隔离复现验收

日期：2026-12-11（北京时间）  
源码基线：`7855437b71591a20c613129e50530c0ee3c323e5`  
隔离目录：`/hy-tmp/final-repro-7855437-20261211`

## 输入

源码来自 GitHub `release/6.18-preview-v1` 的 `git archive` 快照，快照 SHA-256 为
`d4793a9a0e7734c0bc1aaa085e439653a82c7b0148a346d91a0af96ef8b79448`。

最小受限资源包在本机和隔离服务器均校验为 387,273,977 字节，SHA-256 为
`a9882802788bb789b42b4087d2984edb1240d2c36419082e26209112f70d3f39`。

公开工具从固定版本目录复制到隔离目录。Clang 为 Android clang 22.0.2，r596125，
commit `af3fae2c8e67673c43217d0cf75dbf3f268de272`。隔离副本中的 `clang` SHA-256
为 `b50deb7c48633d03c02b15b6508d79768027e80422265d7a4a7f2f13d2f01d97`。
mkbootimg revision 为 `d2bb0af5ba6d3198a3e99529c97eda1be0b5a093`，脚本 SHA-256
为 `37d84b3d162e0bc62e36c1f4e1c63c85ea0caa9f29be023eb2f8efe006ad948`。

## 执行

```sh
BUILD_JOBS=48 scripts/preview/build-preview.sh OUT_DIR CLANG_BIN FIRMWARE_DIR
SKIP_VENDOR=0 ENABLE_FINGERPRINT=0 ENABLE_ADSP=1 ENABLE_VENUS=0 \
  ENABLE_QS_AUDIO=0 ENABLE_REAR_CAMERA=0 \
  scripts/preview/pack-bottom-layer.sh WORK_DIR OUT_DIR/kernel OUT_DIR/package
```

构建和打包均在上述全新目录完成，没有引用旧构建输出目录。资源清单中的
`resource.sha256` 自身是清单文件，校验资源内容时应排除该自引用行。

## 结果

隔离内核构建成功，生成 Image、模块、UFS DTB 和 ordinary DTBO。完整 Vendor
打包成功，`SKIP_VENDOR=0`，生成 `boot_a.img`、`dtbo_a.img` 和 `vendor-ufs.raw`。

本轮产物 SHA-256：

```text
boot_a.img      1f1b0eb9908970bac97238bfa1608edb94555e29da573a8186b1583a6f10ef29
dtbo_a.img      45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8
vendor-ufs.raw  472a6cfe6ec98b90d992750f246e64021416282e1bf7243e6cedf0ab5252d60c
```

本轮验证等级为 `BUILD_ONLY` 与 `PACKAGE_ONLY`。没有进行新的刷机或真机启动验证。

## 资源恢复

本机备份路径为
`artifacts/final-recovery-20261211/tb371fc-q00028-minimal-restricted-resources.tar.zst`。
服务器隔离副本路径为
`/hy-tmp/final-repro-7855437-20261211/resources/tb371fc-q00028-minimal-restricted-resources.tar.zst`。
恢复时解包资源包，按包内 `resource.sha256` 校验，再运行
`scripts/preview/prepare-bottom-layer.sh` 或直接按本页命令执行构建和打包。
