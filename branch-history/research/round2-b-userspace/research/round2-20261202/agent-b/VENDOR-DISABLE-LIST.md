# 进桌面用户态收敛：最小停用 / 清理清单

- 冻结：`Qinyibo/TB371FC-Kernel-Evolution` `review/offline-round1` @ `940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`
- 材料：只读 `D:\capture\test-143-sf-zygote-bisect`（及 `-aux`）、`D:\capture\test-144-sf-tracepipe`（及 `-aux`）。未读 `sf-tracepipe.txt`，未上机，未改用户电脑文件。
- 镜像：两轮 `recoverySha256=90c06b2fb8b8c60b28ddf7fa656a91441768e80d75c5c34b6d0999398505ddf4`
- 目的：锁死修通之后为进桌面减噪、提前准备可逆停用清单。**本清单不是锁死修复，也不宣称锁死根因。**
- 证据等级只用到 E3（本轮次两轮一致）。离线材料不得自称 E4/E5。上一轮 Zygote-only / SystemServer 门禁方案本轮不做主攻。

## 总声明（请先读）

旧 vendor 守护进程在 6.18.65 上反复打开不存在的 `/dev/ion`（logcat：`No such file or directory`），与内核走 dma-buf 堆、用户态仍走 ION 的已知平台差异相符。这是 E2/E3 日志观察，**不是**对内核 ION 代码的解剖。

`adsprpcd` / `sscrpcd` / `cdsprpcd` 的刷屏是**同一 PID 内**的 “will restart after 25/100ms” 自循环，init 并不给它们换新 PID。`flags_health_check` 则相反：每次都是新的 oneshot `exec`。把二者当成同一种 “25ms 守护进程自重启” 会判错停用手段。

知识库记录（ACK-KNOWLEDGE，非本方向证明）：test-143 在停 SF/HWC 时 zygote+system_server 可存活，Stage3 起 SF 后约 3.85s 锁死；test-145 无 zygote 的 tmpfs 内存清扫同样锁死。test-144 kmsg 的 crumb 里出现过 `comm=adsprpcd`（pid 1159/1161，约 261.112s）。**这些不构成 “用户态崩溃导致锁死” 的结论**；停用只作可逆减噪。

可逆通式（候选，不上机执行）：

```sh
# 停止
stop <svc>
# 等价：setprop ctl.stop <svc>
# 回滚
start <svc>
# 等价：setprop ctl.start <svc>
```

执行前应先 `getprop init.svc.<svc>` 确认服务存在且为 running，再停；回滚后复查同属性与 `pidof` / `ps -A`。

---

## 一、必停（最小集：25–100ms 刷屏 + `/dev/ion` 失败）

四条都是“init 拉起一次、进程不退出、内部空转刷 logcat”。共同前因：`open /dev/ion failed: No such file or directory`，随后 `rpcmem_init_internal: ion_open failed`。停掉即可切断该 PID 的刷屏，不修复 `/dev/ion` 缺失，也不解锁死。

百分位方法见 `evidence/restart-intervals.tsv`：同一 PID 上连续两条 “will restart after” 的 logcat 墙钟差，线性插值 `(p/100)*(n-1)`。

### 1. `vendor.adsprpcd`（进程 `adsprpcd`）

| 项 | 143 | 144 |
|---|---|---|
| init 服务 | `vendor.adsprpcd` | 同左 |
| 启动 uptime / pid | 105.832s / **1142** | 102.950s / **1159** |
| init 再拉起 | 1 次，exit=0 | 同 |
| 宣布间隔 | 25ms | 25ms |
| 实测间隔 (ms) | n=7242 min=27 p50=28 p90=29 max=38 mean=28.437 | n=5501 min=27 p50=28 p90=29 max=57 mean=28.440 |
| 样本 | `adsprpcd.c:56:adsp daemon will restart after 25ms...` | 同模式 |

- 可逆停止：`stop vendor.adsprpcd`；回滚：`start vendor.adsprpcd`
- 证据：E3（两轮 logcat 间隔 + kmsg `started service ... has pid` 对齐）
- **不解锁死。**

### 2. `vendor.adsprpcd_audiopd`（第二条 `adsprpcd`，并发）

| 项 | 143 | 144 |
|---|---|---|
| init 服务 | `vendor.adsprpcd_audiopd` | 同左 |
| 启动 uptime / pid | 105.837s / **1143** | 102.956s / **1161** |
| 宣布 / 实测 (ms) | 25；n=7237 min=27 p50=28 p90=29 max=55 mean=28.453 | 25；n=5521 min=27 p50=28 p90=29 max=37 mean=28.334 |

两轮都是两条 `adsprpcd` 同时刷屏。只停 `vendor.adsprpcd` 会留下另一半。合并后 143 间隔 n=14479 min=27 p50=28 p90=29 max=55；144 n=11022 min=27 p50=28 p90=29 max=57。

- 可逆停止：`stop vendor.adsprpcd_audiopd`；回滚：`start vendor.adsprpcd_audiopd`
- 证据：E3
- **不解锁死。**

### 3. `vendor.sensors`（进程 `sscrpcd`，pid 443）

| 项 | 143 | 144 |
|---|---|---|
| init 服务（与 pid 对齐） | **`vendor.sensors`** | 同左 |
| rc 文件（仅解析到） | `/vendor/etc/init/vendor.sensors.sscrpcd.rc` | 同左 |
| 启动 uptime / pid | 96.661s / **443** | 93.466s / **443** |
| 宣布 / 实测 (ms) | 25；n=7183 min=27 p50=29 p90=30 max=48 mean=28.672 | 25；n=5473 min=27 p50=28 p90=30 max=81 mean=28.583 |
| 样本 | `sscrpcd.cpp:109:sscrpcd daemon will restart after 25ms...` | 同模式 |

kmsg 的 `starting service` 列表里**没有**字面名 `sscrpcd` / `vendor.sscrpcd`。与长期存活的 `sscrpcd` pid 443 对得上的是 `vendor.sensors`。上机时应先 `getprop init.svc.vendor.sensors` 再停。

**不要**误停：`vendor.sensors.qti`（143 的 pid 918）、`vendor.sensors-hal-2-0-multihal`、`sensorscal-hal-1-0`。`vendor-sensor-sh` 已在 143 于 105.967s 以 status 127 退出，不在本必停项。

- 可逆停止：`stop vendor.sensors`；回滚：`start vendor.sensors`
- 证据：E3（进程名 + pid 对齐 + 两轮一致）；服务名映射依赖 kmsg，上机再用 `init.svc.*` 复核
- **不解锁死。**

### 4. `vendor.cdsprpcd`（进程 `cdsprpcd`）

| 项 | 143 | 144 |
|---|---|---|
| init 服务 | `vendor.cdsprpcd` | 同左 |
| 启动 uptime / pid | 105.844s / **1146** | 102.965s / **1162** |
| 宣布 / 实测 (ms) | 100；n=1987 min=102 p50=104 p90=104 max=109 mean=103.577 | 100；n=1510 min=102 p50=103 p90=104 max=109 mean=103.502 |
| 样本 | `cdsprpcd.c:56:cdsp daemon will restart after 100ms...` | 同模式 |

实测间隔 103–104ms 为主，与宣布 100ms 及样本间距一致。

- 可逆停止：`stop vendor.cdsprpcd`；回滚：`start vendor.cdsprpcd`
- 证据：E3
- **不解锁死。**

建议一次停四条，再确认 logcat 中 `will restart after` 与 `/dev/ion` 计数不再上涨。四条“will restart after”合计：143=23653，144=18009，与全文件该字符串计数完全相等。

---

## 二、候选（约 5s 的 init 崩溃环，或附属 oneshot；不是 25ms 刷屏）

这些会增加噪声、触发 `flags_health_check`，但节奏是秒级 init 重启，且部分与显示/无线/相机功能相关。本轮**可以准备命令，不默认并进必停集**。

### 5. `vendor.camera-provider-2-4`

- 进程：`android.hardware.camera.provider@2.4-service` 与 `@2.4-service_64`（同一启动序列里两种 tag 都出现）。精确串 `camera-provider-2-4` 在 logcat 为 0，真正的 init 名在 kmsg。
- 现象：启动后 `getProviderImpl: camera provider init failed!`，随后 `LegacySupport: Could not get passthrough implementation for .../legacy/0`。init 以 **exit status 1** 回收并再拉起。
- 次数 / 间隔（143）：starts=44，exits=44，start 间隔 min=1335 p50=5004 p90=5006 max=5015 ms。144：starts=33，同样约 5s 环。
- logcat 跨度：143 为 `01-01 00:01:47.803`→`00:05:12.729`（约 48 个相关 PID）；144 为 `00:01:44.227`→`00:04:18.374`。
- 与 `flags_health_check`：有时序重叠，但**不是一对一**。flags 首次 logcat 143=`00:02:01.274`、144=`00:01:58.174`，比相机首条晚约 13–14s；flags 每次换新 PID，exit 0，参数为 `UPDATABLE_CRASHING`。同一时段还有 `qvrd_vndr` / `sxrd`（signal 6）、`display-color-hal-1-0`（status 1）、`vendor.dspservice`（signal 6）等约 5s 环，flags 不能单独记在相机头上。相机自身确实存在崩溃循环，节奏是 ~5s 换 PID，不是 25ms 自重启。
- 可逆停止：`stop vendor.camera-provider-2-4`；回滚：`start vendor.camera-provider-2-4`
- 证据：E3（启动失败 + init 再拉起，两轮一致）
- **不解锁死。** 停掉只减少 HAL 崩溃与部分 flags 触发。

### 6. `flags_health_check`（不要当成可 `stop` 的长驻服务）

- 形态：`init: starting service 'exec N (/system/bin/flags_health_check UPDATABLE_CRASHING)'`，N 递增。143 解析到 472 个互异 exec 名；logcat `flags_health_check` 940 行（典型为同一 PID 两行：`reset_mode value: 1` + `updatable crashing detected, resetting flags.`）。144：logcat 704 行，exec 名 353 个。
- PID：每次新 PID（143 自 2433 至 15620 等）。
- 对策：停这个 exec **不能**阻止上游可更新服务崩溃。应针对真正崩溃的 updatable（相机等）做候选停用。若只需减 log，可考虑临时注释 `/system/etc/init/flags_health_check.rc` 的触发——那是改 init 配置，回滚要还原文件，不作为本清单默认动作。
- 证据：E3
- **不解锁死。**

### 7. 其他约 5s 环（记录在案，默认不进必停）

kmsg 中与 `display-color` / `qvr` / `sxr` 同节奏（p50≈5.004s）的还有 `vendor.dspservice`、`feature_enabler_client`、`hqkitservice`、`hwdiag`、`qspmhal`、`time_daemon`、`vendor.ims_rtp_daemon`、`vendor.netmgrd`、`vendor.tftp_server` 等（143 约 42–43 次，144 约 32–33 次）。它们不是 25–100ms 刷屏源。本方向不抢着给它们下停用令。

---

## 三、不要盲停

### `qvrd_vndr`、`sxrd`、`display-color-hal-1-0`

- logcat 精确串 `qvrd_vndr` / `sxrd` / `display-color-hal` **两轮都是 0**，不能凭旧印象把它们写成 25ms 刷屏源。
- 但 kmsg **有** init 服务，且在约 5s 崩溃环里：
  - `qvrd_vndr`：143 starts=42，signal 6，首拉 105.924s pid 1175
  - `sxrd`：143 starts=42，signal 6，首拉 105.930s pid 1177
  - `display-color-hal-1-0`：143 starts=43，exit status 1，首拉 102.864s pid 846
- logcat 别名：反复出现 `vendor.display.color@1.5::IDisplayColor/default` 不在 VINTF，`vendor.display.color@1.0-service: Cannot register DisplayColor HAL service`。这是注册失败，不是 25ms 守护进程。
- **本轮不要盲停。** 若后续专门减噪，再单独评审，并准备 `start` 回滚。证据：E3（kmsg 重启环）+ logcat 精确串 0（反证“刷屏在 logcat”）。

### 图形栈（进桌面所需）

不要停：`vendor.graphics.allocator`（186.4s 左右第二实例就是 minigbm AIDL，143 pid=6851 / 144 pid=7273）、`gpu`、`vendor.hwcomposer-3`、`surfaceflinger`、`vendor.qti.hardware.display.allocator`。详见 `GRALLOC-MESA-AUDIT.md`。

### 指纹 `goodix`（附录）

logcat 两轮各 2–3 条：`Failed to open device(/dev/goodix_fp): No such file or directory`，`open goodix hal failed`。kmsg 无 goodix 命中。缺节点，不是 25ms 环，**不进必停集**。

### Wi-Fi / 触控相关服务

`wificond`、`vendor.wifi_hal_legacy`、`touchscreen_hal_service` 只为验收基线保留，见 `CONVERGENCE-SPLIT-PLAN.md`。`touchscreen_hal_service` 在 143 于 103.554s exit status 1 一次，未形成循环。

---

## 四、建议的可逆减噪顺序（方案，不上机）

1. 在 **仍保留** `tb371fc_kdiag` 与 `tb371fc_dsi_delay_ms=180000` 的诊断启动上操作，保证 ADB 窗口。
2. 一次执行四条必停：`vendor.adsprpcd`、`vendor.adsprpcd_audiopd`、`vendor.cdsprpcd`、`vendor.sensors`。
3. 通过标准：上述进程消失；logcat 不再出现对应 `will restart after`；ADB 与 `TB371FC_KDIAG` 心跳仍在。失败则立即 `start` 回滚。
4. 可选第二步：`stop vendor.camera-provider-2-4`，观察 flags 频率是否下降。不要把 qvr/sxr/color 一并盲停。
5. 全程记录：这是减噪，**不是**锁死修复；锁死是否再现交给方向 1/2，不在本清单范围。

计数复核（与任务给定值一致，此处再核）：logcat 行数 143=439837、144=336047；`adsprpcd` 202728/154331，`sscrpcd` 158048/120428，`cdsprpcd` 27832/21154，`will restart after` 23653/18009，`/dev/ion` 23703/18062，`flags_health_check` 940/704。
