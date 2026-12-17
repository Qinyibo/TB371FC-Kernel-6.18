# test-081 两轮证据复核：七个时刻、timeline.py 缺陷、退出码 1 根因

状态：离线分析。**未连接设备、未刷写、未修改 `D:\capture\test-081-run1-FROZEN-20261130-235712\` 与 `D:\capture\test-081-run2\` 中的任何原始文件**（只读）。
产物目录：`D:\capture\test-081-analysis\`（本轮新建）。
标注：**【实测】**=日志里直接读到的值；**【推断】**=由两点对齐或源码语义推出；**【待证】**=需要设备上再取一次证。

---

## 0. 摘要

1. **七个时刻已经分开**，两轮各一张毫秒表（第 2 节）。关键纠正：`0104 → 0106` 是**正常的 USB 重配置**，不是复位；控制台在重配置时被拆掉，**设备此后又活了 74.6 s（run1）/ 75.3 s（run2）才真正 USB 消失**。
2. `D:\capture\timeline.py` 有两个独立缺陷：**把重配置当复位**（采样运气决定对错：run1 侥幸对，run2 错 72.8 s）＋**用字节偏移切字符串**（CRLF 折叠导致窗口偏移 63,087 / 107,334 字节）。
3. `extract-run1-reset.py` 的切片错误根因不是 UTF-8 多字节（两轮文件都是纯 ASCII），而是 **Python 文本模式把 `\r\n` 折叠成 `\n`**，长度少了 63,087 / 107,334 个字符，窗口整体前移。
4. `apply` / `verify` 的退出码 1：**六项配置全部成功**，失败的是第 7 项 `console` 的自检；而这一项的失败信息被它自己执行的 `dmesg -n 4` 挡在控制台外面。根因是 `/proc/sys/kernel/printk` 用 **TAB** 分隔，而脚本用 `cut -d' ' -f1` 去取第一列，取回的是整行。**降低日志级别不是失败原因，是失败原因看不见的原因。**
5. `PREFLIGHT zygote=<unset>` 只描述 `84.67 s` 那一刻；zygote 在 `86.5 s` 就起来了（run1 23:49:43.283 / pid 682，run2 23:55:59.487 / pid 693）。控制台在 zygote 起来 **3.3 s 后**就死了，所以"控制台里看不到 zygote"不能读成"zygote 没启动"。
6. **「看不见」≠「执行失败」**：081 看不到 `STEP console` / `DONE` 是 `dmesg -n 4` 压掉 INFO 造成的观测缺失，退出码 1 是 `fail_count>0`；从 test-082 起这两行在控制台上可见且 `ok=7 fail=0`，exit 1 未再复现（§9.1）。
7. **实体屏成功**：用户目视确认出现过开机动画（三个白点）→ SurfaceFlinger 通路可用，黑屏问题本轮不成立（§9.4，来源为用户观察，非日志）。
8. **撤销"固定 73 秒"**：0106 → USB 消失实测 72.844 / 72.656 / 62.719 s（run1 / run2 / run5），浮动 10 s 量级，不得当固定窗口用（§9.5）。

---

## 1. 证据与产物

### 1.1 原始证据（只读）

| 轮次 | 目录 | 文件（分析时大小） |
| --- | --- | --- |
| run1（已冻结） | `D:\capture\test-081-run1-FROZEN-20261130-235712\` | `console-cdc.txt` 4,387,947 B；`console-chunks.jsonl` 1,108 块；`events.jsonl`；`usb-timeline.jsonl`；`usb-monitor/usb-monitor.jsonl` |
| run2 | `D:\capture\test-081-run2\` | `console-cdc.txt` 7,281,179 B；`console-chunks.jsonl` 1,826 块；`events.jsonl`；`usb-timeline.jsonl` |

run2 在分析开始时仍在写入（4,389,948 B → 7,281,179 B），采集于 `2026-12-01 00:09:56`（本地）结束；本报告使用结束后的稳定值。

### 1.2 本轮产物

```
D:\capture\test-081-analysis\
  timeline_fixed.py          修好的时间线脚本（替代 D:\capture\timeline.py）
  extract-window.py          修好的控制台切片脚本（替代 D:\capture\extract-run1-reset.py）
  out-timeline-run1.txt      重跑输出（run1）
  out-timeline-run2.txt      重跑输出（run2）
  out-window-run1-autoconfig.txt
  out-old-extract.txt        旧脚本输出（用于对比）
  out-new-extract.txt        新脚本输出
  explore.py / markers.py / grep_console.py / show.py / autoconfig_lines.py / level_probe.py   （取证辅助）
```

---

## 2. 七个时刻对照表

### 2.1 每个时刻的判据

| 时刻 | 判据 | 精度 |
| --- | --- | --- |
| 内核真正启动时间 t0 | 用带内核 uptime 前缀的日志行反推：`t0 = host_chunk_time − uptime`。取 `TB371FC_AUTOCONFIG: START`（`[ 84.674944]`）与 `TB371FC_NATIVE_SD … uptime=3.75` 两点互证 | ±0.4 s（一个 4 KiB chunk） |
| PID 0104 枚举 | `usb-timeline.jsonl` 里第一次出现 `USB\VID_1D6B&PID_0104\TB371FC-LINUX618-DIAG` | 采样 0.2 s；真实时刻在 (上一采样, 本次采样] |
| AUTOCONFIG 六项成功 | 控制台里 6 条 `TB371FC_AUTOCONFIG: STEP <name> OK`，取最后一条 | 毫秒（chunk 时间） |
| 控制台最后输出 | 重配置前最后一块 chunk 的时间与内容 | 毫秒（chunk 时间） |
| PID 0106 枚举 | 第一次出现 `…PID_0106\TB371FC-LINUX618-DIAG` | 0.2 s |
| USB 消失 | `usb_absent`，且**下一次出现不是 android_usb**（见 3.1） | 0.2 s |
| R108 重新枚举 | USB 消失后第一次出现 `…PID_0104\TB371FC-R108-STAGE1` | 0.2 s |

### 2.2 run1（`test-081-run1-FROZEN-20261130-235712`）

| # | 时刻 | 时间（本地） | 依据 |
| --- | --- | --- | --- |
| 1 | 内核 t0（6.18） | **23:48:16.889** ±0.4 s【推断】 | `[84.674944]` @ 23:49:41.564；`uptime=3.75` @ 23:48:20.642（两点互证） |
| 2 | PID 0104 枚举 | **23:48:19.736**（真实 ∈ (23:48:17.830, 23:48:19.736]）【实测】 | usb-timeline |
| 3 | AUTOCONFIG 六项成功 | **23:49:41.767 → 23:49:42.439**【实测】 | memfd/dexopt/audio/lights/pdb/fingerprint 六条 `STEP … OK` |
| 4 | 控制台最后输出 | **23:49:46.674**（内核 uptime 89.751）【实测】 | 最后一块 chunk，末行 `type=1400 audit(89.751:340) …` |
| 5 | PID 0106 枚举 | **23:49:48.392**【实测】 | usb-timeline（`previous` = 0104，无中间 absent 采样） |
| 6 | USB 消失 | **23:51:01.236**【实测】 | `usb_absent`，previous = 0106 |
| 7 | R108 重新枚举 | **23:51:12.111**【实测】 | `usb_reappeared`（absent_for 225.391 s 是从更早的采样缺口算的，不可用作本段间隔） |

派生量：t0 → USB 消失 **164.3 s**；控制台最后输出 → USB 消失 **74.6 s**；0104 → 0106 **88.7 s**；USB 消失 → R108 **10.9 s**。

### 2.3 run2（`test-081-run2`）

| # | 时刻 | 时间（本地） | 依据 |
| --- | --- | --- | --- |
| 1 | 内核 t0（6.18） | **23:54:29.667** ±0.4 s【推断】 | `[88.007412]` @ 23:55:57.675 |
| 2 | PID 0104 枚举 | **23:54:32.471**（真实 ∈ (23:54:31.378, 23:54:32.471]）【实测】 | usb-timeline |
| 3 | AUTOCONFIG 六项成功 | **23:55:57.893 → 23:55:58.628**【实测】 | 同上六条 |
| 4 | 控制台最后输出 | **23:56:02.878**（内核 uptime 93.035）【实测】 | 最后一块 chunk，末行 `type=1400 audit(93.035:339) …` |
| 5 | PID 0106 枚举 | **23:56:05.503**【实测】 | usb-timeline（中间有 23:56:04.409 的 absent 采样） |
| 6 | USB 消失 | **23:57:18.159**【实测】 | `usb_absent`，previous = 0106 |
| 7 | R108 重新枚举 | **23:57:36.096**【实测】 | `usb_reappeared` |

派生量：t0 → USB 消失 **168.5 s**；控制台最后输出 → USB 消失 **75.3 s**；0104 → 0106 **93.0 s**；USB 消失 → R108 **17.9 s**。

### 2.4 从表里能读出的三件事

1. **两轮结构几乎一致**：t0 后 2.8 s 出现 0104；88.7 / 93.0 s 后切 0106；切换前 1.7 / 2.6 s 控制台先消失；再 74.6 / 75.3 s 后 USB 消失。
2. **控制台最后输出不是复位时刻**，它比 USB 消失早 74.6 / 75.3 s。两者之间发生的是"控制台设备被拆掉"（见 2.5），不是设备停机。
3. **USB 消失也不是复位完成的时刻**：R108 要再过 10.9 / 17.9 s 才枚举出来；中间那段是复位后重新起 stage-1。

### 2.5 `0104 → 0106` 是什么（**已由 USB 描述符实测**，不再是推断）

test-081 两轮只留下 `usb-monitor`（设备名），没有描述符记录；但 **test-082 起的 aux 目录带 `usb-descriptors.jsonl`**，可以读到完整的接口构成（脚本 `usb_desc_scan.py`）：

| bcdDevice | PID | 接口 | ADB 接口 | 出现阶段 |
| --- | --- | --- | --- | --- |
| 0x0419 | 0104 | `02/02/01` + `0a/00/00` | 无 | stage-1 recovery（4.19 内核） |
| 0x0618 | 0104 | `02/02/01` + `0a/00/00` | 无 | 6.18 内核起来、**adbd 还没起** |
| 0x0618 | 0106 | `02/02/01` + `0a/00/00` + **`ff/42/01`（is_adb=true）** | **有** | adbd 起来、gadget 加上 ADB 功能 |

三份独立轮次的描述符完全一致（test-082-run5 02:36:39.215679、test-083 02:57:20.163872、test-131 22:31:10.383131）。所以：

- **`0104 → 0106` = 设备重新枚举并新增 ADB 功能**，不是复位，也不是"另一种诊断模式"；
- 控制台（CDC ACM，`02/02/01`）随这次重新枚举重建，主机侧因此先看到 COM 口消失、再看到新 PID——与 §2.2/2.3 里"控制台最后输出早于 0106 约 1.7–2.6 s"完全吻合；
- 复位后的 `0104 + bcd 0x0419` 才是"回到 stage-1"，这才是真正的复位后重新枚举。

（test-081 两轮没有描述符文件，所以那两轮的同一判断仍是推断；但由于 082–131 的构成完全一致，把它用到 081 上风险极低。）

---

## 3. `timeline.py` 的缺陷与修正

### 3.1 缺陷 A：把正常 USB 重配置判成复位

旧规则（`D:\capture\timeline.py:55-58`）：

```python
disconnect = next((e for e in events
                   if e['event'] == 'usb_absent'
                   and (hs_t is None or parse(e['utc']) > hs_t)
                   and 'android_usb' in prev_classes(e)), None)
```

它取"握手之后第一个 previous 为 android_usb 的 usb_absent"。问题在于：**0104→0106 之间会不会出现一条 `usb_absent`，取决于 0.2 s 采样器是否正好落在那个空档里**。

- run1：采样没落进空档 → 没有中间 `usb_absent` → 旧规则取到 23:51:01.236，**碰巧正确**。
- run2：采样落在空档（23:56:04.409 一条 `usb_absent`）→ 旧规则取到 **23:56:04.409**，把重配置当成复位，比真实复位 **23:57:18.159 早 73.8 s**。

也就是说这个 bug 的表现依赖采样运气，同一份脚本在两轮里一对一对错。

**修正后的规则**：一次消失算不算复位，看**下一次出现的是什么**——

- 60 s 内又出现 `android_usb` → 重配置（忽略）；
- 出现 `r108_stage1` / `fastboot`，或干脆不再出现 → 复位；
- 只统计"第一次看到 android_usb 之后"的消失（之前的都是 fastboot→stage1→android_usb 的正常上电序列）。

### 3.2 缺陷 B：字节偏移被拿去切字符串

旧代码同时读 `console-chunks.jsonl`（`bytes` 是**字节**数）和 `console-cdc.txt`（文本模式读成 `str`），然后 `text[a:b]`。这里叠了两层错：

1. **文本模式折叠 CRLF**：两轮控制台流的换行 **全部是 `\r\n`**（run1 CR 63,087 个，run2 CR 107,334 个）。Python 文本模式默认把 `\r\n` 变成 `\n`，于是 `len(text)` 比字节数少 63,087 / 107,334。
2. UTF-8 多字节：两轮实测 `non_ascii = 0`，这一层在本批数据上没有触发，但方法上仍然是错的。

净效果：**窗口整体前移最多 63,087 字节（run1）/ 107,334 字节（run2）**，相当于控制台 1.5 分钟的内容；旧脚本的输出会从半行中间开始（见 `out-old-extract.txt` 首行 `em/uid_1000/pid_605`）。

### 3.3 修正后的输出（重跑结果）

run1：

```
1. kernel t0 (6.18)      23:48:16.889   [inferred: host chunk time - kernel uptime]
   anchor                uptime=84.674944s at host 23:49:41.564  (error < 1 chunk ~0.4s)
2. PID 0104 enumerated   23:48:19.736   [0.2s sampler: true moment in (23:48:17.830, 23:48:19.736]]
3. autoconfig steps OK   6 steps, last 23:49:42.439  (memfd, dexopt, audio, lights, pdb, fingerprint)
4. console last output   23:49:46.674   bytes 1483604..1486485
5. PID 0106 enumerated   23:49:48.392   (normal gadget reconfig)
6. USB absent (reset)    23:51:01.236
7. R108 re-enumerated    23:51:12.111
   console silence -> reset       74.6 s
   kernel t0 -> reset             164.3 s
   diag 0104 -> adb 0106          88.7 s
   USB absent -> R108             10.9 s
   reconfigs ignored as resets    0
```

run2：

```
1. kernel t0 (6.18)      23:54:29.667
   anchor                uptime=88.007412s at host 23:55:57.675
2. PID 0104 enumerated   23:54:32.471   [true moment in (23:54:31.378, 23:54:32.471]]
3. autoconfig steps OK   6 steps, last 23:55:58.628
4. console last output   23:56:02.878   bytes 1484429..1486992
5. PID 0106 enumerated   23:56:05.503   (normal gadget reconfig)
6. USB absent (reset)    23:57:18.159
7. R108 re-enumerated    23:57:36.096
   console silence -> reset       75.3 s
   kernel t0 -> reset             168.5 s
   diag 0104 -> adb 0106          93.0 s
   USB absent -> R108             17.9 s
   reconfigs ignored as resets    1
     reconfig at 23:56:04.393 -> back as android_usb/0106 after 1.11 s
```

（旧脚本对 run2 给出的"复位"是 23:56:04.409，比真实值早 73.8 s。）

---

## 4. 控制台切片方法的修正（`extract-window.py`）

修正点：

1. 文件按**二进制**读（`open(path,'rb')`），偏移全部按字节，切片后**只解码切片**。
2. 时间窗的裸时间（`23:49:41`）按**采集当天**的日期解析，不能按"运行当天"——采集跨零点时按今天解析会把窗口推到未来（这是我在写新脚本时踩到的坑，已修）。
3. 输出里同时打印 `sum_chunk_bytes` 与 `file_bytes`，两者不等就说明还有别的折叠源。

实测对比（同一窗口 23:49:41–23:49:49，run1）：

| | 旧 `extract-run1-reset.py` | 新 `extract-window.py` |
| --- | --- | --- |
| 报的字节窗 | 1403807..1490581 | 1403807..1490581 |
| 实际取到 | `text[a:b]`（字符）→ 起点落在半行中间 | `raw[a:b]`（字节）→ 起点是完整行 |
| 长度 | `text_bytes=4324860`（≠ 4,387,947） | `file_bytes=4387947`（= sum_chunk_bytes） |
| 首行 | `em/uid_1000/pid_605` | `[   83.537342] init: Command 'restorecon …` |

注：两轮控制台都是纯 ASCII，所以这里的位移**全部来自 CRLF 折叠**，与 UTF-8 无关；但修法必须同时覆盖两种情况，否则下一批带中文/emoji 的日志会再错一次。

---

## 5. `apply` / `verify` 退出码 1 的真正原因

### 5.1 脚本的退出语义

`tb371fc-autoconfig.sh` 最后一行（`:361`）：

```sh
[ "$fail_count" -eq 0 ]
```

即：**任何一步失败 → 退出码 1**。退出码 1 的含义是"至少一个 step 判失败"，不是"脚本没跑起来"，也不是"日志级别被改低"。

### 5.2 六项都成功（实测）

两轮控制台都能读到 6 条 OK（第 2 节表格第 3 行），且 init 明确记录了两次 exec 的结果：

| 轮次 | apply | verify |
| --- | --- | --- |
| run1 | pid 607，23:49:41.408 起，**23:49:42.439 exited with status 1**（1.017 s） | pid 789，23:49:44.955 起，**23:49:45.377 exited with status 1**（0.470 s） |
| run2 | pid 617，23:55:57.612 起，**23:55:58.628 exited with status 1**（1.005 s） | pid 806，23:56:01.112 起，**23:56:01.753 exited with status 1**（0.498 s） |

**功能上没有失败**：apply 退出后 0.85 s（run1）/ 0.86 s（run2）zygote 就起来了，六项写入也都留在了系统里。

### 5.3 失败的是第 7 项 `console`，而它把自己的失败信息藏起来了

`apply_console`（`:325-330`）：

```sh
dmesg -n 4 || { step_fail console "dmesg -n failed"; return; }
level=$(cut -d' ' -f1 /proc/sys/kernel/printk)
[ "$level" = 4 ] && step_ok console "printk console level=4" || step_fail console "level=$level"
```

链条：

1. `dmesg -n 4` **成功**，控制台级别被降下来——证据：切点之后，init 的 INFO 级 printk 副本（`starting service` / `Created socket` / `processing action`）从"切点前 17,898 条 printk 行里有 822 条"变成 **0 条**；切点后仍有 39,158 条 printk 行，全部是 ERROR/WARN 级【实测】。
2. `log()` 用 `<6>`（KERN_INFO）写 `/dev/kmsg`（`:29`），级别 4 下 **INFO 不再上控制台**。
3. 于是 `STEP console OK/FAIL …` 与最后的 `DONE mode=apply ok=… fail=…` 两行**在控制台上完全看不到**——两轮全文检索 `STEP console` / `DONE mode` / `dmesg -n` 都是 0 条【实测】。这正好解释了"为什么只看到 6 项 OK 却退出 1"。
4. `cut -d' ' -f1 /proc/sys/kernel/printk` 取不到 "4"。同一台设备 076 轮的读回文件（`evidence/los23/local-test-076-watchdog-pretimeout/console-level.txt`）十六进制为 `38 09 34 09 31 09 37 0A` = `"8\t4\t1\t7\n"`，**分隔符是 TAB**；`cut -d' '`（空格分隔）会把整行当成第 1 列，得到 `"4\t4\t1\t7"`，与 `"4"` 比较为假 → `step_fail console` → `fail_count=1` → 退出码 1。
5. `verify_console`（`:332-336`）用的是同一句读法，所以 verify 也必然退出 1（实测两轮 verify 都是 status 1）。

### 5.4 结论与两种可能

**主结论（【推断】，证据链完整）**：退出码 1 来自 `console` 这一步的读回校验；`cut -d' '` 与 TAB 分隔不匹配使它恒为失败；而失败信息因为同一步刚把控制台级别降到 4 而被隐藏。

**需要设备上一句话确认的分支**：如果读回首列不是 `4`（例如 `dmesg -n` 实际没生效），那失败就是"级别真的不是 4"，属于真问题而不是解析 bug。两种情况用同一条命令即可区分（下面 5.5）。

### 5.5 在设备上验证它的最小方法（本轮未执行）

```bash
# 1) 直接看脚本自己写进 kmsg 的结论（控制台上看不到，kmsg 里还在）
adb shell 'dmesg | grep TB371FC_AUTOCONFIG'
#    期望看到:  STEP console FAIL level=4<TAB>4<TAB>1<TAB>7
#              DONE mode=apply ok=6 fail=1 elapsed=1.0s failed=[console]
#    若 level 后面是 4<TAB>4...  → 确认是分隔符 bug
#    若是别的数字               → 确认是级别真的不对

# 2) 一句话对比两种取法
adb shell 'cat -A /proc/sys/kernel/printk'                      # 看分隔符与当前值
adb shell "cut -d' ' -f1 /proc/sys/kernel/printk | cat -A"      # 旧写法: 返回整行
adb shell "awk '{print \$1}' /proc/sys/kernel/printk"           # 建议写法: 返回 4
```

**建议的最小修法**（改脚本，不改设备）：

```sh
level=$(awk '{print $1}' /proc/sys/kernel/printk)   # 按空白切, TAB/空格都行
[ "$level" = 4 ] && step_ok console "printk console level=4" || step_fail console "level=[$level]"
```

失败信息里用 `level=[$level]` 把不可见字符括起来，下次一眼能看出是 `[4	4	1	7]` 还是 `[6]`。

---

## 6. `zygote=<unset>` 的正确表述

实测时间线（run1）：

```
23:49:41.408  init: starting service 'exec 15 (… tb371fc-autoconfig.sh apply)'
23:49:41.564  [ 84.735991] TB371FC_AUTOCONFIG: PREFLIGHT zygote=<unset> system_server=
23:49:42.439  apply exited with status 1
23:49:43.283  init: processing action (zygote-start); starting service 'zygote' → pid 682
23:49:46.674  控制台最后一条输出
23:49:48.392  USB 重新枚举为 0106（控制台端口已消失）
```

run2 同构：PREFLIGHT `zygote=<unset>` 在 23:55:57.893（uptime 88.07），zygote pid 693 在 **23:55:59.487** 起来。

所以：

- `zygote=<unset>` 是 `getprop init.svc.zygote` 在 **uptime 84.7 s（run1）/ 88.1 s（run2）那一刻**的返回值；`post-fs-data` 本来就在 `zygote-start` 之前，`<unset>` 是**预期**结果，不是异常。
- 它**不能**被解读成"整个实验期间 zygote 没启动"：两轮 zygote 都在 apply 退出后 0.85 s 内启动（pid 682 / 693）。
- 而且控制台在 zygote 启动后 **3.4 s（run1）/ 3.4 s（run2）**就随 gadget 重组消失了，所以**"控制台里看不到 zygote 之后的东西"**是观测通道的限制，不是 zygote 没起来。
- `system_server=`（空）同理：那一刻 system_server 还没起，之后的状态本轮**没有观测到**（控制台与 ADB 都不在）。

---

## 7. 仍然缺什么（不要用推断补）

1. **控制台消失后那 75 s 里设备在做什么**：这条对 **test-081 两轮**成立（当时 CDC 已拆、ADB 从未可用，没有任何日志通道）。**从 test-083 起已经不是空白**：采集器同时抓了 `android-logcat.txt` / `kernel-kmsg.txt`（见 §9.9），后续轮次的这一段有覆盖；081 的这段仍然只能标"未观测"。
2. **USB 消失到 R108 之间的 10.9 / 17.9 s**：是"复位完成→重新枚举"还是"枚举延迟"，现有数据不能区分。
3. **081 那次 `console` 步的失败文本**：082 起能看到 `STEP console OK printk console level=4`，但 081 的 `FAIL level=…` 原文仍未取得——只能上机 `dmesg | grep`（5.5）。081 的根因仍是推断，**但 082 起已不再复现**（9.1 有 41 份抓取的量化）。
4. ~~**0106 的 composition 到底是什么**~~ —— **已解决**（§2.5）：`0104→0106` 是设备重新枚举并新增 ADB 接口（`ff/42/01`, is_adb=true），由 USB 描述符实测确认，不再是推断。
5. run1 的 `usb_reappeared.absent_for_s` 字段（225.391 s）跨过了多个采样缺口，不能当"USB 消失了 225 s"用。
6. **0106 之后 adbd 是否真的能被主机连上**：描述符证明 ADB 接口存在，但 081 两轮 `adb.snapshot_ok=0`、`kmsg_bytes=0`，说明主机侧并没有成功取到数据。接口存在 ≠ 通道可用，这两件事要分开写。

---

## 8. 复现命令

```powershell
cd D:\capture\test-081-analysis
python timeline_fixed.py "D:\capture\test-081-run1-FROZEN-20261130-235712" "run1 (FROZEN)"
python timeline_fixed.py "D:\capture\test-081-run2" "run2"
python extract-window.py "D:\capture\test-081-run1-FROZEN-20261130-235712" "23:49:41" "23:49:49" "autoconfig"
python grep_console.py "D:\capture\test-081-run1-FROZEN-20261130-235712" "TB371FC_AUTOCONFIG" 40
```

两个脚本都只读原始目录，不写回、不改名、不移动任何原始文件。

---

## 9. 收尾补充（test-082 审查要求，2026-12-01）

### 9.1 「看不见」与「执行失败」必须分开写

| 说法 | 正确表述 |
| --- | --- |
| 看不到 `STEP console` / `DONE` | **观测缺失**：`dmesg -n 4` 把 console_loglevel 降到 4，`log()` 用 `<6>`（INFO）写的那两行不再上控制台【实测：081 全文 0 条】 |
| 退出码 1 | **执行结果**：脚本最后一行 `[ "$fail_count" -eq 0 ]`；与日志级别是否降低、控制台是否可见**无关** |

两者可以各自单独发生。081 是"执行失败 ＋ 失败信息看不见"同时发生；082 起两行都出现在控制台，说明那次升级后的镜像里该步骤已经是成功路径：

```
test-082-run5  [ 89.498497] TB371FC_AUTOCONFIG: STEP console OK printk console level=4
test-082-run5  [ 89.546310] TB371FC_AUTOCONFIG: DONE mode=apply ok=7 fail=0 ...
```

【实测】从 test-082 起全部 41 份抓取都出现 `STEP console OK`（每轮 2 条：apply + verify），一次 FAIL 都没有。也就是说 **081 的 exit 1 在 082 及以后未再复现**。

进一步的批量核对（本轮新增，扫描 `D:\capture\**\console-cdc.txt`）：**test-082-run4 起共 41 份抓取，`DONE mode=apply ok=7 fail=0` 与 `DONE mode=verify ok=7 fail=0` 各出现 1 次，无一例外**。

这里有一对必须一起读的观测：

| 轮次 | 控制台上能否看到 `STEP console` / `DONE` | 结果 |
| --- | --- | --- |
| test-081 run1/run2/run5 | **看不到**（全文 0 条） | apply / verify 均 exit 1 |
| test-082-run4 起（41 份） | **看得到**（含内核时间戳前缀） | apply / verify 均 `ok=7 fail=0` |

"看得见"与"全通过"是**成对变化**的，说明两批镜像之间有两处行为变了之一：脚本的读回写法变了，或内核控制台过滤行为变了。也因此可以确认：**不是**"日志级别降低必然导致 exit 1"，082+ 恰恰是"级别看起来仍是 4、INFO 照样上屏、7 步全过"。

（补充：`test-082-run1` / `test-082-run3` 有控制台抓取但全文 **0 条** `AUTOCONFIG` 行，说明那两轮二阶段根本没走到 `post-fs-data`，不能拿来判断 console 步；可比较的起点是 **test-082-run4**。）

顺带一个值得记下的事实：`[ 89.498497] … STEP console OK printk console level=4` 与紧随其后的 `[ 89.546310] … DONE …` 都带内核时间戳、都是 INFO 级，却在"level=4"之后照样上屏。内核 6.16 起引入 **per-console loglevel**，全局 `console_loglevel` 与某个控制台自己的过滤级别可以不一致——这是"脚本读到 4、控制台仍打印 INFO"的一个技术上自洽的解释【推断，未在设备上核实】。

**仍然待证的矛盾**：工作区的源文件

`…\tb371fc-graphics-vendor\scripts\stage-081\tb371fc-autoconfig.sh`（mtime 2026-11-30 23:10）

**仍然是** `level=$(cut -d' ' -f1 /proc/sys/kernel/printk)`，而 `/proc/sys/kernel/printk` 在 6.18 里仍是 TAB 分隔（`kernel/sysctl.c` 的 `proc_dointvec` 写完一个值跟 `'\t'`，与 076 的十六进制证据 `8\t4\t1\t7` 一致）。按这份源码，`level` 会拿到整行，应当 FAIL；但 082 起实测全 OK。

所以只有两种解释：

1. 082 起的镜像里烧的是另一份已修补的脚本（工作区这份不是构建输入）；
2. 该内核/该控制台的过滤与读回行为不同（如 per-console loglevel），使 `cut` 拿到的确实是 `4`。

本轮不上机，无法二选一。**在设备上一条命令即可定案**（见 §5.5 的 `cat -A` / `awk` 对比）。在定案之前，不要对外说"根因已修复"；正确说法是"**081 的 exit 1 在 082 及以后未再复现，机制待定**"。

### 9.2 Zygote / system_server 的后续实际状态（不是"整个启动过程"）

test-082-run5 同一个 boot 内的三行【实测】：

```
02:36:33.760  [ 88.620576] TB371FC_AUTOCONFIG: PREFLIGHT zygote=<unset> system_server=
02:36:35.619  init: ... started service 'zygote' has pid 747
02:36:37.416  [ 92.280377] TB371FC_AUTOCONFIG: PREFLIGHT zygote=running system_server=
```

- `zygote=<unset>` **只**描述 uptime 88.62 s 那一刻；+1.86 s zygote 启动，+3.66 s 的 verify 已读到 `zygote=running`。
- 正确写法："apply 时刻 zygote 尚未启动；随后同 boot 内 zygote 起来；verify 时刻为 running。"
- `system_server=` 为空同样只是那两个采样时刻；本批抓取在 zygote 起来 3.4 s 后就失去控制台，**之后 system_server 的实际状态没有观测**，既不能写"没启动"，也不能写"启动了"。

### 9.3 `D:\capture\timeline.py` 已在原位修补

- 原文件备份为 `test-081-analysis\timeline-original.py`，`D:\capture\timeline.py` 已替换为修正实现（与仓库 `scripts/analysis/test-081/timeline_fixed.py` 同源）。
- 修正的两点：① 复位判定改为"消失之后下一次出现的是什么"，不再把 0104→0106 当复位；② 字节偏移按字节切片，不再拿去索引解码后的字符串。
- 重跑结果与 §3.3 一致（`run1` 复位 23:51:01.236、`run2` 复位 23:57:18.159）。

### 9.4 实体屏成功的证据（新增，用户目视）

- **用户确认屏幕上出现过开机动画（三个白点）**。【用户观察，非日志证据，按用户口述记录】
- 含义：SurfaceFlinger / composer / allocator / EGL 这条通路**已能把帧送到 DSI 并显示**，此前"黑屏"的结论在本轮不成立。
- 边界：开机动画由 `bootanim` 绘制，与 Launcher / SystemUI 是否起来是两件事。它证明**显示通路可用**，不证明 framework 完整启动。
- 记录口径：结论里写"**实体屏成功（开机动画可见，三白点）** —— 来源：用户目视"，不要写成"framework 启动成功"。

### 9.5 撤销"固定 73 秒"：0106 → USB 消失的间隔是浮动的

| 轮次 | PID 0106 枚举 | USB 消失 | 间隔 |
| --- | --- | --- | --- |
| test-081-run1 | 23:49:48.392 | 23:51:01.236 | **72.844 s** |
| test-081-run2 | 23:56:05.503 | 23:57:18.159 | **72.656 s** |
| test-081-run5 | 00:12:53.821 | 00:13:56.540 | **62.719 s** |

- 三次分别是 72.8 / 72.7 / 62.7 s，**差 10 s 量级**，随轮次变化。任何"固定约 73 s 窗口"的表述作废，不得再用它做预测或做判据。
- 同一轮的"控制台沉默 → USB 消失"也在变：run1 74.6 s、run2 75.3 s、run5 65.2 s【实测】。
- test-081-run5 的完整七时刻（同法）：t0 00:11:18.620 / 0104 00:11:21.040 / 六项 OK 00:12:46.337–00:12:47.196 / 控制台最后输出 00:12:51.337 / 0106 00:12:53.821 / USB 消失 00:13:56.540 / R108 00:14:06.056。

### 9.6 若后续判定 "Framework 未启动"，先查门禁、不要动图形栈

- 显示通路已有 9.4 的正面证据；在门禁问题被排除之前，不要改 composer / allocator / EGL / DRM。
- 门禁检查顺序：`post-fs-data` 里 autoconfig exec 的退出码 → `zygote-start` 是否触发 → `init.svc.zygote` 后续取值 → `init.svc.system_server` 后续取值 → `apexd.status` / `odsign.verification.done` → `sys.boot_completed` 与 `OnBootPhase_*`（注意 §2.3 的 bootAnimationComplete 闸门）。
- 判定"未启动"必须有对应时刻的实测取值，不能再用早期一次 `<unset>` 外推。

### 9.7 控制台通道对 Framework 的可见性上限（对 §9.6 的量化）

对 `D:\capture\` 下全部 **64** 份 `console-cdc.txt` 做统一扫描（脚本 `framework_gate_scan.py`，输出 `out-framework-gate-scan.txt`）：

| 观测项 | 命中份数 | 说明 |
| --- | --- | --- |
| `TB371FC_AUTOCONFIG: START` | 46 | 二阶段走到了 `post-fs-data` |
| `init: … started service 'zygote' has pid N` | 48 | zygote 进程确实被拉起来 |
| `PREFLIGHT zygote=running`（verify 那一次） | 41 | 同一 boot 内后续采样已看到 running |
| `SystemServerTiming` | **0** | — |
| `system_server` 的 pid（servicemanager 调用者） | **0** | — |
| `sys.boot_completed=1` | **0** | — |

**结构性结论**：CDC 控制台在 0104→0106 重配置时被拆掉，时间点在 zygote 启动后约 3 s；因此**控制台这条通道在结构上就看不到 Framework**（system_server、SystemServerTiming、boot_completed 一条都不会出现）。所以：

- 任何"Framework 未启动"的结论**不能**建立在控制台空白上——空白是通道限制，不是证据；
- 要判定 Framework 状态，必须另开一条在 0106 之后仍存活的通道（ADB logcat / kmsg 流），或用下一轮开机的 `pstore`、`/proc` 快照；
- 反过来，"`PREFLIGHT zygote=running` 有 41 份"说明**zygote 这一步在绝大多数轮次都成功**，争议点不在 zygote 起没起，而在它之后。

（注：`test-116` / `test-116b` / `test-117` / `test-121` 等 18 份抓取连 `AUTOCONFIG: START` 都没有，属于二阶段未到 `post-fs-data` 的另一类失败，与 console 步无关。）

### 9.8 描述符证据把"重配置"从推断升级为实测

test-082 起 aux 目录里的 `usb-descriptors.jsonl` 带完整接口表，用 `usb_desc_scan.py` 读出来的三阶段构成（test-082-run5 / test-083 / test-131 三份完全一致）：

| bcdDevice | PID | 接口 | ADB | 含义 |
| --- | --- | --- | --- | --- |
| 0x0419 | 0104 | `02/02/01` + `0a/00/00` | 否 | stage-1 recovery（4.19） |
| 0x0618 | 0104 | `02/02/01` + `0a/00/00` | 否 | 6.18 内核、adbd 未起 |
| 0x0618 | 0106 | `02/02/01` + `0a/00/00` + `ff/42/01` | **是** | adbd 起来、gadget 加 ADB |

由此可以确定三件事：

1. **控制台断流有了机制解释**：0106 那次是**整个设备重新枚举并新增 ADB 功能**，CDC 控制台端口必然重建；主机先丢 COM 口、再看到新 PID，顺序与时间差（1.7–2.6 s）都对得上。控制台消失 ≠ 设备异常。
2. **"0106 = 复位后重新枚举"彻底作废**：真正的复位后枚举是 `PID 0104 + bcd 0x0419`（回到 stage-1）。`bcdDevice` 的 `0x0618` 正好编码 6.18，可以直接当"这一轮跑的是 6.18 内核"的指纹。
3. **"ADB 接口存在"与"ADB 通道可用"是两件事**：描述符证明 0106 带 ADB 接口，但 test-081 两轮主机侧 `adb.snapshot_ok=0`、`kmsg_bytes=0`，没有成功取到数据。后续要判定 Framework 状态，需要的是"通道可用"的证据，不是"接口存在"。

（脚本与输出：`usb_desc_scan.py`；对 test-081 两轮无描述符文件，故 §2.5 中对应判断在 081 上仍是推断。）

### 9.9 "75 秒空白"只属于 test-081：后续轮次已经补上了通道

`D:\capture\` 下带 `android-logcat.txt` 或 `kernel-kmsg.txt` 的轮次（部分）：

| 轮次 | android-logcat.txt | kernel-kmsg.txt |
| --- | --- | --- |
| test-080 | 378 MB | 124 MB |
| test-083-sd-handoff-delay | 28 MB | 6.8 MB |
| test-085-stop-bootanim | 222 MB | 64 MB |
| test-103 | 145 MB | 30 MB |
| test-105 | 291 MB | 97 MB |
| test-131-stop11hals-boot | 110 MB | 40 MB |

也就是说：**0106（ADB 接口出现）之后的状态，后续轮次是靠 logcat/kmsg 观测的，不再依赖 CDC 控制台**。以 test-131 为例（只陈述观测，不解释该轮设计）：

- logcat 共 365,987 行，最后一行 `01-01 00:03:42.358`；
- 能跟到 `system_server` 的 `SystemServerTiming`，但**只到 `OnBootPhase_100`**（`DisplayManagerService` 32 ms、`OnBootPhase_100 took 33 ms`），之后没有 500/550/600/1000；
- 全轮没有 `sys.boot_completed=1`。

这说明"framework 走到哪"在后续轮次是可测的，且**卡点可以具体到某个相位**（这一轮是 100）。但这属于 A/C 线的启动门禁结论，本文件只负责把"哪条通道在什么时候可用"记清楚，避免再把"控制台空白"当成"framework 没起来"。

（另：test-131 目录里还有 `post205-zygote-131.txt`、`pre185-stop11hals.txt` 两份过程记录，属于 A/C 线产物，本文不引用其结论。）

