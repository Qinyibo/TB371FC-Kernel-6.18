# 最少压力测试（只读安全，不要求刷机）

目的：配合路线二，用已有镜像验证“采集是否扰动时序”，以及在自然窗口里是否留下未配对 ENTRY。本 Agent 不执行。

所有步骤都假定主执行端已经在机、设备已处于现有 kexec/Android 采集流程。不要新刷 UFS，不要改 SID，不要关 IOMMU。

## 测试 A：存活对照（必须先做）

**触发：** 复用当前 60 Hz 镜像，在约 `115s` 仅停 `zygote` / `zygote_secondary`（同 test-125）。然后启用 `scripts/route2-enable-trace.sh enable`，主机启动 `route2-host-drain.ps1`，观察 60–90 秒，**不要**再 start zygote。

**预期：**

- 设备保持 `TB371FC-LINUX618-DIAG` 在线，CDC 不断；
- `TB371FC_HB` 的 `commit`/`fdone` 继续增加，`fdt=0`；
- `route2-trace.pipe` 增长，`lost` 可接受；
- 不出现新的静默复位。

**失败（证伪 2A 配置）：** 开 trace 后心跳停或 USB 掉线。先 `disable`，去掉 `sched_switch` 再试。不要进入测试 B。

## 测试 B：自然窗口（一次变量）

**触发：** 在测试 A 通过后，保持同一 trace 集与同一内核。按 test-127 方式：先停 zygote 入稳态，再干净 `ctl.start zygote`，让 `system_server` 自然启动。不要同时改 `panic=`、`maxcpus`、HAL 集合。

**预期观察（不是根因）：**

- 若仍在 SS 启动后静默锁死：主机 `route2-trace.pipe` 应在 USB 消失前已有最后数百条事件；
- 分析未配对的 binder ioctl/txn、clone、memfd 以及最后 `sched_switch`；
- kmsg 仍可能没有 panic 栈——这与历史一致，不视为采集失败，除非 pipe 也是空的。

**记录：** USB `android_usb` 消失时间、Stage-1 再现时间、CDC/kmsg 最后一行、pipe 字节数与最后 20 条事件（UTC+8）。

## 测试 C：单变量 panic 间隔（可选，后做）

若要核实 test-132 的 9.77 秒线索，只改 **一个** 参数：例如在同一镜像上只改 `panic=1`（不改 `hardlockup_panic`），或只改 `hardlockup_panic=1`（保持 `panic=10`）。比较 USB 断连到 Stage-1 再现的间隔。在得到自然锁死栈之前，这仍只是时序线索。

## 不要做

- 不要用大量 `dd`/`fsync` 或 8 路 APK 读当第一压力（test-126 E1 已排除存储/内存压力作为充要条件）。
- 不要开 KASAN 或全局 function_graph 作为最少测试。
- 不要把测试 B 的未配对路径直接写成 E4 根因；没有符号化栈之前最高仍是候选。
