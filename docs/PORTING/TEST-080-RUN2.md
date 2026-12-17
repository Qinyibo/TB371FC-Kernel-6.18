# test-080 第二次运行记录（2026-11-30 20:00–20:03）

## 0. 一句话

**握手时序修正生效了**（等满 6 秒再发触发串），ADB 也正常上线；但 **ADB 窗口只有 1–2 分钟就掉 USB**，图形配置来不及应用，设备随后再次进入无枚举状态。

---

## 1. 这轮比上轮好在哪

| 项 | 上轮（19:38） | 本轮（20:00） |
|---|---|---|
| 触发串时机 | `handoff ready` 后 **0 s** 就发（早 5 s） | **等满 6 s** 再发 |
| 握手结果 | stage1 直接 END，设备卡死 | `handshake_sent` 后 ADB 正常上线 |
| 采集器 | 未运行 | **先于 reboot 启动**，抓到 70 MB logcat / 21 MB kmsg / 1.6 MB CDC |

握手事件（`evidence/los23/test-080-run2/events.jsonl`）：

```
12:00:16.782  console_attached COM3 / opened
12:00:20.313  handshake_marker_seen cpu
12:00:25.844  handshake_marker_seen ready
12:00:35.798  handshake_sent   (ready 之后 9.95 s)
12:02:27.032  stream_started android-logcat.txt
```

## 2. 失败点：ADB 窗口太短

```
12:02:27  ADB 上线（采集器开始拉 logcat）
12:03:03  主机准备推送配置 → adb: no devices
12:04:xx  之后 64 秒 adb / fastboot / COM 全部无枚举
```

设备侧当时的状态（40 万行 logcat 里的最后进度）：

```
01-01 00:04:19  SystemServerTiming: InitBeforeStartServices took to complete: 97ms
```

**`StartDisplayManager` 一次都没出现** —— Framework 还没开始启动，USB 就先掉了。

## 3. 结论

- 不是配置脚本的问题，**是可用窗口不够**：从 ADB 上来到 USB 掉线约 100 秒，而图形栈必须在 Framework 启动前应用。
- 连续性证据：`console-cdc.txt` 在掉线前仍有内核输出，说明**内核当时还活着**，不是 panic。
- 因此本轮把训练目标改为 **启动配置固化**（test-081 A 线），不再依赖手工重放。

## 4. 证据

| 文件 | 位置 | 说明 |
|---|---|---|
| `events.jsonl` | 本目录 | 握手、USB、ADB 事件（21 KB） |
| `usb-timeline.jsonl` | 本目录 | USB 采样（199 KB，注意 `sample_failed` 占多数） |
| `snapshots.jsonl` | 本目录 | ADB 快照（240 KB） |
| `console-chunks.jsonl` | 本目录 | CDC 分块（45 KB） |
| `android-logcat.txt` | `D:\capture\test-080\`（本地） | 70 MB，未入库 |
| `kernel-kmsg.txt` | `D:\capture\test-080\`（本地） | 21 MB，未入库 |
| `console-cdc.txt` | `D:\capture\test-080\`（本地） | 1.6 MB，未入库 |

> 大文件不入库，按仓库约定只保留哈希与位置。需要时从 `D:\capture\test-080\` 取。

## 5. 下一轮（test-081）的输入

- A 线：把 allocator/mapper/Mesa/PDB/lights/audio/memfd 固化成启动时自动生效
- B 线：用本轮 70 MB logcat + 21 MB kmsg + 1.6 MB CDC 查 USB 掉线根因
- C 线：集成验证（组件哈希、ELF 依赖、init 顺序、namespace 可见性）
- D 线：采集保障（USB 采样修复、采集开销评估）
