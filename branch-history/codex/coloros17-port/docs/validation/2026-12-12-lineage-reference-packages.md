# Lineage 参考底层包验证记录

> 历史轮次。指纹、Venus、QS 与 Codec2 的资源缺口已在 v2 补齐。下文状态仅适用于原轮次，最新证据见 [LOS v2](../validation/2026-12-12-los-v2.md)。

测试日期为 2026-12-12（北京时间），目标设备和槽位尚未执行刷写。

## 固定输入

- ACK 上游提交：`c22205f6c5bc5c483d45ffd8d39340a505976a2a`
- 外置补丁结果树：`26fcec53b66ea85a00aaf7f2bf4ace516fe69cb6`
- 内核产物：`/hy-tmp/tb371fc-build-out`
- 内核 `Image`：`7822b7b3a3eb61101879ef62f6ea83fa15d8533418bfd834832e1bc9a2820a69`
- Venus `venus.mdt` 及 `b02..b10,b19` 已从仓库私有资源恢复并校验
- QS 音频固件：`tfa98xx_QS.cnt`，SHA-256 为 `a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81`

## 生成结果

| 变体 | 结果 | boot_a.img | dtbo_a.img | vendor-ufs.raw |
| --- | --- | --- | --- | --- |
| baseline | `BLOCKED`，旧主机 `mkfs.erofs` 不接受 `--mount-point=/vendor` | 未采用 | 未采用 | 未采用 |
| QS | `BUILD_ONLY`，三件套完整生成 | `d216aa2d4847adba5ad5d88e1723ee1e7911e703bd09ef526cad7f4876e1c08` | `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8` | `b0eb7aff50baec2510926160f1cdbc1f684f2c54cf52cead97f7543eab816230` |
| Venus + QS | `BUILD_ONLY`，补齐 Venus 后重新生成 | `79f6773c3fe58b0ca02dd13e12a95281b33511fba109e05efeca2460de15ccc6` | `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8` | `94e55c287865d559a49aa7643fa0ebb80d6c4539460921d015f613e06d75160e` |

Venus + QS 变体的远端路径为 `/hy-tmp/tb371fc-final/package-venus`。`verify-package.py` 已检查三件套、SHA256 和未包含 `recovery_a.img`。

## 本轮当时的缺口

- 指纹底层输入缺少 `tb371fc_qseecom_compat.ko`、`sg.ko`、`tb371fc_goodix_fp.ko` 和 `tb371fc_km64_hmac_init`。源码已经在 `tools/bringup-20261207/`、`tools/biometrics/`，需要在同一 ACK `Module.symvers` 下运行 `scripts/third-party/build-tb371fc-fixes.sh`，再放入 `fp-src/`。
- C2 V4L2 运行包缺少 `bin/hw/android.hardware.media.c2-service-v4l2`、`lib64/libv4l2_codec2_common.so`、`lib64/libv4l2_codec2_components.so` 和 `etc/` 运行时文件。源码在 `android/c2-v4l2/`，需要完整 LOS/Soong 工作区和固定的 `android-16.0.0_r2` 依赖后构建。
- 远端旧 `package-baseline` 失败的根因是 EROFS 工具参数差异，已通过使用 QS/新主机 `mkfs.erofs` 重新生成验证包绕过。正式入口仍需在目标主机预检 `mkfs.erofs --help`。

## 实机状态

当前仅完成主机侧打包和只读完整性检查，状态为 `BUILD_ONLY`。本机没有可用 `adb` 或 `fastboot` 命令，未执行刷写。刷写前必须核对 `product: spinel`、`unlocked: yes`、A 槽和候选哈希，并获得用户确认。`recovery_a`、`userdata` 和 `metadata` 不在允许写入范围内。
