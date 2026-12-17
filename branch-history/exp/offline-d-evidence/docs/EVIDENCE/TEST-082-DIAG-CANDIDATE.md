# test-082 诊断候选（最终：Android 侧实例已进 vendor）

日期：2026-12-01
状态：**离线构建完成，未刷写**。基线 `0081b37`，本版落实审查三条（诊断窗口 / EROFS / 哈希语义）。
分支：`exp/offline-d-evidence`

---

## 1. 本次三处修正

| # | 问题 | 落实 |
|---|---|---|
| 1 | initramfs 实例过不了 switch_root，失效点（Android 起来后 62–73 s）没有设备侧证据 | 按 A 线已验证流程把 `los23-diag-beacon.sh` 与 `tb371fc-diag-beacon.rc` 打进 **vendor**，重算 vendor 哈希、重写 image-list、重打 recovery。两个实例用 `tag=stage2` / `tag=android` 区分 |
| 2 | vendor 是 **EROFS**，debugfs 不适用 | 改用 `mount -t erofs -o loop,ro` → `cp -a` → `install` → 从同目录既有文件复制 SELinux 标签 → `mkfs.erofs -zlz4hc -T0 -U <uuid> -L <label>` → `fsck.erofs` → 挂载读回逐件核对 |
| 3 | `images.sha256` 被写成 gz 哈希 | `images.sha256` = 未压缩镜像哈希（`*.raw`），`transport.sha256` = `.gz` 哈希，两者分开、按 081 R2 原格式 |

## 2. 最终产物与哈希

### 2.1 recovery 候选

| 项 | 值 |
|---|---|
| 文件 | `outputs/tb371fc-linux618-android16/local-test-082-diag/tb371fc-android16-firststage.img` |
| 大小 | 80,601,088 B |
| **sha256** | `806fc4422eb50583d51092d952a1eb34319a3f67c7fe94fd5d1e961cb259a5f3` |
| 081 R2 基线 | `9224a76c89721ccb9c5b02703058858d365475afd24e1f0f4569ddc54123fef9` |
| Stage-2 initramfs | `715c7820d96daad5c00d94404f9a4ca68e5b5807f4ea7154698bcf20f5daaf15` |
| 内嵌 beacon | `9b9b9b70ce6472aac4654a0e90f9d2faff33613241ef1baddf133f318641eaef` |
| 内嵌 `/init` | `af15cd3104ec6e2243601cdefbbb2f66a174d44fd8ac81ce8b011b4809042b5b` |

kernel `fc5f3832…`、dtb `a2d8321e…`、recovery_dtbo `fddb6b6a…`、payload Image/board.dtb/cmdline
全部与 081 R2 **逐字节相同**（`diag/VERIFY-RESULTS.txt`）。

### 2.2 新 vendor 镜像

| 项 | 值 |
|---|---|
| vendor.raw | `ea088ba93f1425347368fd55592dfffb9f27313e989c75fbde92ad10f37868ea`，537,067,520 B |
| vendor.gz | `a0cc90df28c8e8c22337f01943f17715dc46df11f7e30f58e4ee43ba8ab7af9a`，385,561,554 B |
| 基线 vendor.raw | `3c51c02d…`（081 R2，已核对一致后才动手） |
| EROFS fs | 501,829,632 B（lz4hc），补齐到分区 537,067,520 B |
| 新增文件 | `/vendor/bin/los23-diag-beacon.sh` `5f9c29fd…` 0755 `u:object_r:vendor_file:s0`<br>`/vendor/etc/init/tb371fc-diag-beacon.rc` `96359c6a…` 0644 `u:object_r:vendor_configs_file:s0` |
| AUTOCONFIG | `/vendor/bin/tb371fc-autoconfig.sh` 打补丁后 `801a9ec9…`（level 3 + awk） |

EROFS 校验记录（`/var/tmp/tb371fc-082-vendor/build.log`）：
`Filesystem magic 0xE0F5E1E2`、`fsck.erofs` 通过、读回 `PASS`（mode + SELinux 标签 + sha256）。
为什么用 lz4hc：分区大小恰好等于旧文件系统大小（131120 块），新增两个文件必须靠更紧的压缩腾出空间；
EROFS 的 lz4/lz4hc 共用同一磁盘格式，内核解码不变。

### 2.3 image-list（重写后，已嵌入 recovery 并读回核对）

```
data 158011760 67bb43eeee88ce85f06e042accc80486666cc74f7973325c6794da5bf4235707
system 1334271980 6bcc3cc42f832a844d00f5204535e09346fd314635df784a42f8d7d227ef7567
vendor 385561554 ea088ba93f1425347368fd55592dfffb9f27313e989c75fbde92ad10f37868ea
```

`images.sha256`（未压缩）与 `transport.sha256`（gz）分开写，均输出到
`outputs/.../local-test-082-diag-vendor/`：

```
# images.sha256
6bcc3cc4…  system.raw
de0f4736…  vendor.raw
67bb43ee…  data.raw
# transport.sha256
774e4a04…  system.gz
b5956a0a…  vendor.gz
0a0628d0…  data.gz
```

## 3. 两个实例的互斥与退出

| 实例 | 启动点 | 状态目录（pid 锁） | 退出条件 |
|---|---|---|---|
| `tag=stage2` | Stage-2 `/init` 在 UDC 绑定后后台启动 | `/tmp/tb371fc-diag/beacon.pid`（initramfs 命名空间） | console **曾经成功**且之后连续 5 轮 console 与 TF 都不可用 → 主动退役（switch_root 后其 root 失效，属预期）；主机未接入时不会退役 |
| `tag=android` | vendor `.rc`：`on post-fs-data` / `sys.usb.ffs.ready=1` / `sys.boot_completed=1` | `/data/vendor/tb371fc/diag/beacon.pid` | 正常服务生命周期；`init` 重启即重开 |

- **互斥**：同一命名空间内由 pid 文件互斥；跨命名空间没有共享锁，但 `switch_root` 后
  stage2 实例的 `/dev/ttyGS0`、`/proc/mounts`、TF 路径全部失效 → 按上表 5 轮后自行退出，
  与 Android 实例的启动（`post-fs-data` 在 switch_root 之后）在时间上不重叠。
- **可识别**：两条 `DIAG_READY` 与每轮 `BEACON` 都带 `tag=stage2|android`，万一同时出现也能分辨。
- **TF 与 CDC 解耦**：`emit()` 里 console 写失败只影响 `link`，TF 行照写；TF 找不到时打
  `<3>TF unavailable`。

## 4. 上机启动方式

训练/刷写由执行端按授权流程做，本次只给命令与文件清单：

```powershell
# 1) TF 卡根目录放三份镜像 + image-list（与 recovery 内嵌的一致）
#    outputs/tb371fc-linux618-android16/local-test-082-diag-vendor/
#      system.gz  data.gz  vendor.gz
#    outputs/tb371fc-linux618-android16/local-test-082-diag/image-list
# 2) 写入 recovery_a 并启动
fastboot flash recovery_a outputs/tb371fc-linux618-android16/local-test-082-diag/tb371fc-android16-firststage.img
fastboot reboot recovery
```

设备侧诊断输出：CDC 控制台（`/dev/ttyGS0`，1D6B:0104→0106）+ `/dev/kmsg`（level 3）+ TF
`<TF>/tb371fc-diag/diag-<boot8>-<epoch>.log`。主机侧用既有采集器抓 CDC，
`los23-usb-monitor.ps1` 独立记录 USB 时间线。

## 5. 数据量与判读

- 每 2 s 一轮 5 行；本机 3 tick 实测 961 B → 约 **160 B/s ≈ 576 KB/h**，占控制台 1.5%。
- 关键判读：`BEACON` 停止而 `USB` 行显示 `udc=configured` → 内核/USB 两侧状态；
  `WDT … left=` 的斜率给出 bite 时刻；`FRAME phase=` 给出 Framework 最后阶段；
  `AUTOCONFIG DONE ok/fail/failed=` 直接给出失败项。

## 6. 回退

- recovery：刷回 081 R2 `9224a76c…`；
- vendor：刷回 `vendor-graphics-v2.raw`（`3c51c02d…`），或连同 system/data 一起回到 081 R2 组合；
- 注意 recovery 的 image-list 与 TF 上的三份镜像**必须成对替换**，否则校验不通过。

## 7. 未解决风险

1. EROFS 重组在构建机上验证的是“结构 + 哈希 + 标签”，真机首次启动仍需确认 vendor 可挂载
   （`fsck.erofs` 已过，风险低）。
2. SELinux 仍为 permissive；enforcing 需给 shell 域写 `ttyGS0`、读 watchdog sysfs、写 TF 的规则。
3. TF 挂载点与可写性需真机确认；失败会打 `<3>TF unavailable`。
4. 两个实例在 switch_root 瞬间的理论重叠已用 tag 区分并在文档说明；真机上若看到
   两条 `DIAG_READY`，属预期过渡，不是重复采集故障。

## 8. 上机前收尾（W29）

- **watchdog_ping 解析按 078 真机格式重写**：`249.238687: watchdog_ping: watchdog0 err=0`。
  按 `watchdog_ping:` 之后取实例名 + `err=`；`err=0` 记为该实例最后一次成功喂狗，
  `err!=0` 单独计数并记录最后失败时刻，绝不混进成功时间。回归测试用的是
  `local-test-078-ashmem-nmi-collector/watchdog-trace.txt` 原件
  （sha256 `3d13562c…`），输出见 `diag/watchdog-078-regression.txt`：
  `pings_ok=[watchdog0@249.238687] fail=[]`；追加一条 `err=-110` 后成功时间不变、
  `fail=[watchdog0 n=1 last=252.000000]`。
- **TF 路径**：同时认 `/dev/mmcblk*`（initramfs）与 `/dev/block/mmcblk*`（Android vold）；
  只读挂载不认，必须通过真实写入探测；仍然只以 mmcblk 来源判定，UFS（`/dev/sd*`）永不触碰。
  找不到可写 mmcblk 时打 `<3>TF unavailable`。
- 最终哈希见 §2（本文件已更新为重建后的值），五件图形组件读回全部 PASS。
## 9. test-082 第二次上机前的 sd-samples 修复（W30）

第一次上机在 Stage-1 被拒：`SD identity samples did not match vendor`。
根因：`build-test-082.sh` 从 081 R2 的 run 目录 `cp -a` 后没有重新生成 `sd-samples`，
三条 vendor 样本仍是旧 vendor（`3c51c02d…`）的块哈希。

修复：`build-test-082.sh` 增加一步，只要 vendor 变了就按打包器原规则重算
（1 MiB 块，索引 0、`blocks//2`、`blocks-1`，`blocks = raw_size // 1 MiB`），
**替换** vendor 行、保留 system 三行；重算前先用 image-list 里的 vendor raw sha256
校验源镜像。重新生成的三条（`/tb371fc-sd-samples`，已内嵌并读回核对）：

```
vendor 537067520 0 2110dde3ba783e1ddaf3bc1dc44240264fcc64cc99e292030133b21cc34961a6
vendor 537067520 256 6331f390ca0e4b33d1ea0df866093fd6ecfcb33484b9cbbc3076205300a03160
vendor 537067520 511 30e14955ebf1352266dc2ff8067e68104607e750abb9d3b36582b8af909fcb58
```

`verify-test-082.sh` 现在会从 Stage-2 initramfs 里取 `/tb371fc-sd-samples`，
并用 `/var/tmp/final-vendor.raw` 独立重算三个块做逐条比对（三条 PASS）。
`fsck.erofs /var/tmp/final-vendor.raw` 通过；两个 beacon 文件仍在镜像内
（`9b9b9b70…`、`96359c6a…`）。