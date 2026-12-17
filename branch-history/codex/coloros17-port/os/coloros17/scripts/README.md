# scripts

保存可重复执行的审计、适配、构建和打包脚本。脚本必须拒绝缺失输入和哈希不匹配。

`verify-inputs.py` 是后续流程的第一道检查。使用 `--manifest manifest/target-ota.json`，也可以用 `--ota` 指定同一版本的另一个本地路径。

`verify-baseline.py` 检查 LOS v3 对照中的 TB371FC init/fstab 输入。它需要 `--artifacts artifacts/2026-12-12/los-preflight` 和 `--target-manifest manifest/target-ota.json`。

## 准备离线构建输入

`prepare.py` 校验原版 OTA、冻结标签解引用的提交与 Full V3 归档 SHA-256。工具直接读取 ZIP 内的 payload，只恢复明确选择的分区。默认恢复 `system`、`system_ext`、`product`，也可用 `--cache` 校验并引用已经恢复的分区。供体 `vendor` 和启动镜像等只作为审计输入。脚本不会处理供体底层固件，也不会生成 `super`。

```sh
python3 os/coloros17/scripts/prepare.py \
  --ota "$OTA" --bundle "$FULL_V3" --out "$OUT" \
  --partitions system system_ext product vendor
```

新增产物 `INPUTS.json` 包含来源、镜像大小及 SHA-256。省略 `--cache` 会按 payload 恢复缺少的镜像。可重试未完成的输出目录，已有镜像必须匹配 payload 声明的 SHA-256。受限资源的回解使用通用的 `scripts/third-party/resources/recover.py`，输入准备只校验归档。

`audit-interfaces.py` 直接读取准备好的 EROFS 镜像和冻结 LOS v3 组合的 raw vendor 镜像。需要支持 `--ls`、`--cat` 的 `dump.erofs`，本机验证使用 1.9.4。

```sh
python3 os/coloros17/scripts/audit-interfaces.py \
  --inputs "$OUT/INPUTS.json" --base-vendor "$LOS_VENDOR_RAW" \
  --dump-erofs "$DUMP_EROFS" --out "$OUT/INTERFACES.json"
```

`INTERFACES.json` 是静态清点，未求值 APEX、SKU 和 ODM 合并后的结果。可选 `--llvm-readelf` 会清点 Gatekeeper、KeyMint、DRM Composer 和 Codec2 的直接 ELF 依赖，并核验 Codec2 组件哈希。最终候选仍需运行对应 Android 版本的 `checkvintf` 和 SELinux 编译检查。
