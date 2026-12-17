# LineageOS 23 参考打包

先按[资源清单](../../docs/resources/README.md)恢复 v3。Linux 主机设置绝对路径 WORK、RESOURCE_ROOT、KERNEL_OUT、MKBOOTIMG（脚本目录）和 LLVM_BIN（clang-r596125 的 bin）。KERNEL_OUT/source 应指向已应用系列的 Git 树。使用不含空格的构建路径，需要 dtc、cpio、mkfs.erofs、make 和 root 权限。

```sh
export WORK RESOURCE_ROOT KERNEL_OUT MKBOOTIMG LLVM_BIN
export PATH="$LLVM_BIN:$PATH"
bash scripts/los23/native/pack-ack618-ufs-cloud.sh
package="$WORK/ufs-pack/latest/transfer"
python3 scripts/los23/reference/audit-los.py "$package" "$RESOURCE_ROOT/resources.json"
```

默认使用已校验的 vendor 模块。需重建时，先在完整仓库执行以下命令，并在同一环境执行打包。映射和加载策略限定为本轮配置。完整性审计按 v3 锁定的二进制校验，变更产物需同步评审清单。

```sh
export MODULE_DIR="$WORK/modules"
bash scripts/third-party/build-tb371fc-fixes.sh "$KERNEL_OUT/source" "$KERNEL_OUT" "$MODULE_DIR"
```

成品审计需要支持 `--extract=目录` 的 fsck.erofs，可通过 `--fsck` 指定。产出 boot_a、dtbo_a、vendor-ufs.raw、BUILD.json 和 SHA256SUMS。super 使用单独核对的 LOS system_a 配对。打包不操作设备。历史变体见 [验证记录](../../docs/validation/2026-12-12-los-v2.md)。
