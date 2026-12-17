# test-081 r2 · 候选已修正并重新打包（2026-11-30 23:50）

**一句话：** 审查提出的两处缺陷都已修好，vendor 和 recovery 都已重打并通过独立解包验证；TF 卡上已经是修正后的镜像。**现在只缺设备** —— 本机看不到 adb / fastboot / 串口设备。

---

## 1. 这一版改了什么

### 修 1 · `echo <unset>` 语法错误（审查 `647eb959` 指出）

```diff
-log "PREFLIGHT … system_server=$(getprop … || echo <unset>)"
+log "PREFLIGHT … system_server=$(getprop … || echo '<unset>')"
```

未加引号时 `<unset>` 被当成输入重定向，回退分支读的是名为 `unset` 的文件，不是打印字符串。

### 修 2 · PDB fixture 可能复用真实 UFS 分区的符号链接

原来的 `apply_pdb` 只要看到 `/dev/block/bootdevice/by-name/frp` 是个有效符号链接就报 `ok` 直接返回。
如果上一轮留下的链接指向**真实 FRP 分区**，这一轮根本不会建 RAM loop fixture，却会显示成功。

现在改为：只在本轮 fixture 的 backing file 匹配
`/data/local/tmp/tb371fc-pdb.*/pdb-test.raw` 时才复用；
`verify_pdb` 遇到非本轮的链接直接 `FAIL`。

---

## 2. 新产物与哈希

| 项 | 值 |
|---|---|
| vendor 镜像 | `vendor-graphics-v2.raw` · 537,067,520 B |
| vendor sha256 | **`3c51c02dfe12adeef339173f2b76138c5fd0a76966b5dbb09908fd60b8ad1bc5`** |
| 与 077 基线差异 | added 3 / removed 0 / changed 0（2787 → 2790 条目） |
| recovery r2 | `local-test-081-autoconfig-r2\tb371fc-android16-firststage.img` · 80,596,992 B |
| recovery sha256 | **`9224a76c89721ccb9c5b02703058858d365475afd24e1f0f4569ddc54123fef9`** |
| recovery 内 vendor 条目 | `vendor 399337714 3c51c02d…` |

## 3. 独立验证（不是采信构建日志）

用 `fsck.erofs --extract` 把新镜像完整解包到 `/var/tmp/tb371fc-extract-v2r2/` 后重算：

| 检查 | 结果 |
|---|---|
| 镜像 sha256 | `3c51c02d…` ✅ |
| 镜像内 `bin/tb371fc-autoconfig.sh` | `c0fd8d55…` ✅（第 85 行已是 `echo '<unset>'`） |
| `sh -n` / `bash -n` | **0 / 0** ✅ |
| `etc/init/tb371fc-autoconfig.rc` | `99a83bca…` ✅ |
| `etc/permissions/tb371fc-no-fingerprint.xml` | `5995f173…` ✅ |
| fsck.erofs | rc=0 ✅ |
| TF 卡上的副本 | 实测 `3c51c02d…` ✅ 与本地一致 |
| recovery 镜像 | 实测 `9224a76c…` ✅ 与 `.sha256` 一致 |

> 注意：`/var/tmp/tb371fc-minigbm-a16/extract-v2/` 是**旧镜像**的解包（里面还是 `944c161e…` 的旧脚本），
> 不能拿它判断本轮；本轮一律用 `extract-v2r2`。

## 4. R1（mapper）现在的结论

镜像里确实同时存在两套 mapper：

```
lib64/hw/mapper.minigbm.so                              839,112 B   native AIDL 5.0
lib64/hw/android.hardware.graphics.mapper@3.0-impl-qti-display.so   69,360 B   HIDL
lib64/hw/android.hardware.graphics.mapper@4.0-impl-qti-display.so   94,792 B   HIDL
etc/vintf/manifest/mapper-minigbm.xml                   @5.0/minigbm   native
etc/vintf/manifest/android.hardware.graphics.mapper-impl-qti-display.xml   HIDL 3.0/4.0 default
```

**判断：风险低，可以按现状上机。** 理由：

1. allocator 二进制里有 `getIMapperLibrarySuffix`，它自己按 VINTF 的实例名去加载 `mapper.<suffix>.so`，
   走的是 AIDL 5.0 路径，不经过 HIDL qti mapper；
2. 这套组合在 test-075 已经真机跑出过开机动画，不是新引入的变量；
3. HIDL qti mapper 是给 qti display HAL 用的，gralloc 5.0 不经过它。

**上机后 30 秒内可证伪**（如果 R1 真的发作，这一步会立刻暴露）：

```
adb shell lshal | grep -i mapper
adb logcat -d | grep -iE 'mapper|BAD_BUFFER|gralloc'
```

## 5. 现在的阻塞点：没有设备

```
adb devices        → 空
fastboot devices   → 空
COM ports          → 只有 COM1（主板串口，不是平板）
```

GFX 卡侧不需要再做任何事：`T:\TB371FC-LOS23\vendor-graphics-v2.raw` 已经是修正版（实测哈希一致），
回退用的 `vendor-074.raw` 和 076 recovery 也都在。

## 6. 设备接上后的上机步骤

```powershell
# 1) 设备进 fastboot 后
pwsh -File <HOST-HOME>\Documents\Codex\deepseek-bridge\workspaces\tb371fc-graphics-vendor\scripts\los23-deploy-081.ps1 -TfDrive T -Flash

# 2) 不加 -Flash 则是干跑，只打印命令、不写任何分区
```

脚本只做两件事：确认 TF 上的 vendor 哈希 → `fastboot flash recovery_a <r2>`。
不写 UFS、不碰固件分区、不写其它槽位。

**回退：** `fastboot flash recovery_a <076 firststage.img>`，并在 TF 上选 `vendor-074.raw`。

## 7. 采集（本轮必须改的两点）

- `--seconds` 拉到 **1800**，或跑到复位为止（上一轮 900 s 到点自停，正好错过复位）
- USB 采样已换成 PnP 独立通道（`pnputil` 中文标签解析已修）

**判据顺序：** allocator `running` → `IAllocator/default` 注册 → `dumpsys SurfaceFlinger` 可响应 →
`service check activity` = found → 屏幕有内容 / `screencap` 非 0 字节。

## 8. 证据

- `tb371fc-graphics-vendor/evidence/20261130T151125Z-v2/`：build-v2.log、image.sha256、image-diff.txt、target-files.tsv、mapper-r1-check.txt、extract-v2r2.log
- 代码提交：`tb371fc-graphics-vendor` @ `06c914e`
