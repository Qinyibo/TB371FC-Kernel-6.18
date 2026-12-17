# test-080 采集评估（D 线，2026-11-30）

对象：test-080 的 70 MB logcat / 21 MB kmsg / 1.6 MB CDC 与主机侧时间线。
性质：**全部分析与代码修订都在离机完成**，本轮没有执行 ADB / Fastboot / 串口 / 刷写。
本文件回答三件事：积压、影响、补救；并给保稳所需的**最小**调整。

---

## 结论 1：70 MB logcat 与 21 MB kmsg 是实时流，不是历史积压

采集器的 logcat 命令是：

```
logcat -b main -b system -b crash -b events -v threadtime -T 500
```

`-T 500` 的语义是"先输出该缓冲区最后 500 行，然后继续跟随"。四个缓冲区合计
**最多约 2000 行**（按 threadtime 每行 120–160 B 计，约 0.25–0.35 MB）。所以：

- **不可能**由 `-T 500` 产生 70 MB；
- 采集器也从不使用 `-d` / `-t`（整库 dump），没有第二条能一次性倒出历史库的路径。

反推速率（ADB 存活按 90 s 计，若按 120 s 则更低）：

| 通道 | 体积 | 速率 | 行速率（≈130 B/行） | 正常启动参考 |
|---|---|---|---|---|
| logcat | 70 MB | ≈ 780 KB/s | ≈ 5000–6000 行/s | 0.3–3 MB/min |
| kmsg | 21 MB | ≈ 233 KB/s | ≈ 1800–2000 行/s | 数十 KB/min |
| CDC | 1.6 MB | ≈ 18 KB/s | — | 与 console 一致 |

**判断**：这是**日志洪水**（某个服务 crash-loop、某驱动 printk 刷屏、或 adbd/logd
重试风暴），不是缓冲区历史。两条旁证：

1. kmsg 不可能由 console 产生——`ttyGS0` 是 115200 baud，理论上限约 11.5 KB/s，
   比 233 KB/s 低 20 倍。21 MB 只能来自 `adb shell cat /dev/kmsg`，即**内核在刷屏**。
2. 若是一次性 dump，第一行的 `threadtime` 会远早于 `events.jsonl` 的
   `capture_started`；下次取证只需两条命令即可证实（见 §4）。

顺带说明：`-T 500` 本身**保留**。它把"接上时的一次性回灌"限制在 2000 行以内，
正好避免"把历史当成实时"——这次的量级恰恰证明它没在回灌。

## 结论 2：采集对设备的影响——带宽不是瓶颈，CPU 与 ffs 拷贝才是

| 项 | 数值 | 占 USB2 HS 实测可用带宽（≈280 Mbit/s） |
|---|---|---|
| logcat 780 KB/s | 6.2 Mbit/s | ≈ 2.2 % |
| kmsg 233 KB/s | 1.9 Mbit/s | ≈ 0.7 % |
| CDC 18 KB/s | 0.14 Mbit/s | ≈ 0.05 % |
| 合计 | ≈ 8.2 Mbit/s | **≈ 3 %** |

所以**不是**采集把 USB 带宽吃满导致掉线。真正要看的成本在设备侧：

- logd 格式化 + adbd 通过 ffs 批量端点拷贝，约 1–2 µs/行 + 1–2 µs/行；
- 6000 行/s 时约 20 ms CPU/s（≈ 单核 2 %），2000 行/s kmsg 再加约 0.5 %；
- 这些开销本身不致命，但在**已经处于 bark/超时边缘**的设备上（076 的 250.659 s
  最后一次喂狗）会压缩余量。换句话说：**采集更可能是"加重"而不是"触发"**，
  在没有反证之前不能把掉线归因于采集。

最小调整（不改架构、默认值不动，操作时按需加参数）：

| 调整 | 做法 | 预计效果 |
|---|---|---|
| 减少 logcat 缓冲区 | `--logcat-buffers main,crash` | 洪水场景下少 30–50 % 体积，保留崩溃与主日志 |
| 保持有界回灌 | 保留 `-T 500`，禁止 `-d`/`-t` | 避免把历史当实时 |
| 速率可见 | `--progress-seconds 30`（默认） | 每 30 s 一条 `progress`，直接看 `logcat_bytes_per_s` / `kmsg_bytes_per_s` |
| 设备侧 console 不动 | 不改 `loglevel`、不改 `console=` | 保持 CDC 通道可用 |

如果 test-081 里 `progress.logcat_bytes_per_s` 仍然 >500 KB/s，优先怀疑**日志洪水源**
（B 线的活），而不是采集器。

## 结论 3：USB 枚举通道失败的根因与补救（已修 + 独立脚本）

`pnp sample invalid` 全程失败不是"PowerShell 不可用"，而是两处**解析/报错**缺陷：

1. **pnputil 解析依赖英文标签**。旧代码只认 `Instance ID:` 这一行头；本地化 Windows
   打印的是 `实例 ID:`，于是每个样本都被判为"无效"，`usb_sample_failed` 一路涨到
   2230 条。**已修**：不再看标签，直接从输出里提取任意
   `USB\VID_xxxx&PID_xxxx\instance` token；"输出里连一个实例 ID 都没有"才判无效。
2. **PnP 回退把异常吞成一句话**。旧回退把 `Get-CimInstance -Filter "Present = TRUE"`
   放在 `$ErrorActionPreference='Stop'` 下且没有 catch，任何异常都不会打印哨兵，
   现场只能看到 `pnp sample invalid`，没有任何原因。**已修**：两条查询变体
   （先 `Get-PnpDevice -PresentOnly`，再 `Get-CimInstance`），每条都带
   `__PSE_END__` 成功哨兵 / `__PSE_ERROR__ <真实异常>` 失败哨兵，异常文本现在写进
   `usb_sample_failed.error`。

本机实测（只读枚举，未触碰设备命令）：

```
pnp_inventory()      -> ['USB\VID_18D1&PID_D00D\HA1W0JA3']  855 ms   (Get-PnpDevice)
pnputil_inventory()  -> ['USB\VID_18D1&PID_D00D\HA1W0JA3'] 1550 ms
```

（这台机器上正好有一台 TB371FC 停在 Fastboot，枚举被正确识别为 `fastboot` 类。）

**独立补救**：新增 `los23-usb-monitor.ps1`，不依赖 Python、不碰 adb、输出自己的
JSONL，可直接与采集器并行跑：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\los23-usb-monitor.ps1 `
  -OutFile "D:\capture\test-081\usb-monitor.jsonl" -IntervalSeconds 1
```

- 后端顺序：`Get-PnpDevice -PresentOnly` → `Get-CimInstance`；本机实测 801 ms/样本。
- 查询失败写 `usb_sample_failed{error, stale, last_ok_utc, last_matching_interfaces}`，
  **保留上一次状态，绝不写空列表**；全部失败时退出码 3。
- 状态跳变写 `usb_changed{present, classes, previous}`，分类与采集器一致
  （`android_usb` / `r108_stage1` / `fastboot`）。
- 本机试跑：3 个样本、0 失败、识别到 `fastboot`、退出码 0（`usb-monitor-test.jsonl`）。

两者并行不冲突：都只是只读 PnP 查询，不占用 COM 口，也不连 ADB。

## 4. 保持长采与失联记录（test-081 推荐命令）

```powershell
$collector = "<repo>\host-work\session-helpers\2026-11-28-codex\los23-local\los23-evidence-collect.py"
python $collector "D:\capture\test-081" `
  --adb "D:\TB371FC\platform-tools\adb.exe" `
  --console-port COM7 `
  --usb-backend pnp --usb-interval 0.2 `
  --logcat-buffers main,crash `
  --seconds 3600 --extend-seconds 600 --post-loss-seconds 120 `
  --handshake
```

- 默认 `--seconds 3600`、`--post-loss-seconds 120`；`--extend-seconds 600` 表示到点时
  设备仍在运行（USB 有接口 / ADB 在线 / 最近 10 s 内有数据）就继续，可反复接续。
- 停止条件只有截止时刻或 Ctrl-C；USB 重配置、CDC 静默、ADB 掉线都不会结束采集。
- `--usb-backend pnp` 让 USB 枚举从一开始就走 PnP，不用先丢 3 个 pnputil 样本。

**下一次只要三条命令就能判定"是不是积压"**（B 线可直接用）：

```powershell
Get-Content android-logcat.txt -TotalCount 3        # 第一行 threadtime
Get-Content android-logcat.txt -Tail 3              # 最后一行 threadtime
Select-String -Path events.jsonl -Pattern '"event": "capture_started"'
```

首行 `threadtime` 与 `capture_started` 相差数分钟以上 → 存在历史积压；相差毫秒级 →
就是实时洪水。kmsg 同理比对第一行的 `,<usec>,` 时戳。

## 5. 本轮改动清单

| 文件 | 改动 |
|---|---|
| `los23-evidence-collect.py` | pnputil 解析去掉英文标签依赖；PnP 双查询 + 真实错误；`usb_sample_failed.error` 带原因；`--logcat-buffers`；`channel_counters` 增加 `bytes_per_s` / `elapsed_s` |
| `los23-usb-monitor.ps1` | 新增：独立 PnP 轮询进程，自有 JSONL，失败保留状态 |
| `tests/test_evidence_collect.py` | 新增本地化 pnputil 解析、PnP 错误透传两项；共 35 项通过 |
| `tests/RESULTS.txt` | 重新生成 |

**没有改**：采集时长默认值、失联窗口默认值、CDC/ADB 采集结构、握手逻辑、`-T 500`。
