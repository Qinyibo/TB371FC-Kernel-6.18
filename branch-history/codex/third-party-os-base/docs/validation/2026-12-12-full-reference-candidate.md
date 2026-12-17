# 2026-12-12 完整 LineageOS 参考候选

> 历史轮次。指纹、Venus、QS 与 Codec2 的资源缺口已在 v2 补齐。下文状态仅适用于原轮次，最新证据见 [LOS v2](../validation/2026-12-12-los-v2.md)。

本轮使用 ACK 6.18.65 已准备输出 `/hy-tmp/tb371fc-build-out`，没有重新编译内核。所有构建和打包操作在矩池云节点 `px2-jcy.matpool.com:29907` 完成。

## 指纹与 QS 构建

`build-tb371fc-fixes.sh` 使用匹配的 `Module.symvers` 编译了以下模块。`tb371fc_km64_hmac_init` 因节点没有 Android/Bionic sysroot，恢复了历史 ARM64 ELF。

```text
tb371fc_qseecom_compat.ko  0cf0ad23e8fc7274c77dc00f20ee4d076be10a8f2e07c60ec3972d1ee558856f
sg.ko                     c1118bfb442ee7c4bfc68d532b10ec3fc2c4242ec40ab46c8a6b7e6136a229aa
tb371fc_goodix_fp.ko      741493438a40472531c651489339f1c902010fc53ac829a6a9e4c3aee891ae45
tb371fc_goodix_diag.ko    945decfd1c405b95684993b94b0b40865d2b2d950f6e599de5ec1829957a4f8a
tb371fc_firstcard_listen.ko 2c3b6efe83451ab7851833802352c5403a8f080d0e729fa99bfea919afeb3b9f
tb371fc_km64_hmac_init    2dc2695cb0a542581a4ef48f1f54d71a6e6d10ed2df782ff7e2f9fdffcd76ca9
```

QS 输入已恢复并通过脚本内 SHA-256 检查。

```text
tfa98xx_QS.cnt            a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81
snd-soc-tfa98xx.ko        4a4d5313d20bbd098639f64cd98130146bc26fa625d44a2552037452ec6a395c
audio.primary.kona.so     b4198e6752bbf94dc6aba2a851cdb2c408b6d9e0697efe98614ce168644cffd3
```

## Codec2 运行包

使用 `artifacts/resource-recovery-20261212/supplement/codec2` 恢复，没有重建 Soong。服务 ELF 为 AArch64 PIE，动态依赖与 Android 16 用户空间匹配。

```text
android.hardware.media.c2-service-v4l2  a07bfc77d9759d537f25bdc36adeb159b4de3beabce9d930bbb2a88ffded1f9a
libv4l2_codec2_common.so                2f9bc5d4d8996f75e79fcc0f8883d8a51ade499e14a0e4ae452767c1a6b71838
libv4l2_codec2_components.so            cc24b1ddddf02ce989b14f6925a2c5f8a1c3b66fcda35cf662c2a3dd818b90c9
```

## 候选包

远端输出目录为 `/hy-tmp/ack-61865-planA/ufs-pack/run-20261212-134322.SsvLvGma/transfer`。`verify-package.py` 已通过，目录不包含 `recovery_a.img`。

```text
boot_a.img      79f6773c3fe58b0ca02dd13e12a95281b33511fba109e05efeca2460de15ccc6
dtbo_a.img      45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8
vendor-ufs.raw  3139768b02e87452ba9ee312827cef1badc3939456bcba8eda01ab736e7f1e6f
```

打包日志明确记录 `ENABLE_FINGERPRINT=1`、`ENABLE_C2_V4L2=1`、Venus 固件检查通过、QS 固件检查通过以及四扬声器驱动/HAL 集成。该候选尚未刷写设备，不能标记为 `DEVICE_VERIFIED`。

## 已知阻塞与处理

- `tb371fc_km64_hmac_init.c` 需要 Android/Bionic sysroot。节点没有该 sysroot，因此恢复历史 ELF，并保留独立脚本，未来提供 sysroot 后可从源码重编译。
- 首次严格打包发现 `/hy-tmp/ack-61865-planA/adsp-fw/tfa98xx_QS.cnt` 及 QS 模块路径未恢复。已从历史 vendor-pack、匹配内核输出和已编译 `tb371fc_firstcard_listen.ko` 补齐，严格打包随后通过。
- 当时云端 tools 快照不完整，导致 SKIP。Git 及内核输出均存在五个驱动，v2 直接采用匹配树内模块。
- 本机缺少 PATH 中的 adb/fastboot，但历史 platform-tools 已可执行。版本为 37.0.3-16887417。尚未连接设备，未执行任何刷写。
