# fstab

保存 TB371FC 物理 UFS 和动态分区的 fstab。不得复制目标包的 `my_*` 分区和 SM8750 专属挂载。

## 生成与读回

以下命令从仓库根目录运行。

```sh
python3 os/coloros17/scripts/plan-ufs.py \
  --inputs "$PREPARED/INPUTS.json" --base-vendor "$LOS_VENDOR_RAW" --out "$MOUNT_PLAN"
python3 os/coloros17/scripts/stage-ufs-dtb.py \
  --boot "$LOS_BOOT_A" --plan "$MOUNT_PLAN" --dtc-bin "$DTC_BIN" --out "$STAGED_DTB"
```

两个输出目录分别包含 `fstab.tb371fc`、`ufs-mounts-overlay.dts` 与布局清单，
以及应用覆盖后的 `board-ufs.dtb` 和读回清单。使用第一份 fstab 替换候选
ramdisk 中的同名文件。板级 DT 和 ramdisk 来自同一份挂载清单。
晚期 `/data` 挂载入口见 [init](../init/README.md)。

已在本机用冻结 boot v2 和真实 EROFS 镜像验证。保留 `/metadata` 的 ext4、
`/misc` 与 A 槽设备规则。前四项逻辑分区及对齐占用约 2.46 GiB。
容量只计算这四个镜像，其他 Oplus 资源须待组成候选后单独核算。
