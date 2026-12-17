# Codex 交接 · 休眠

## 1. 只读

```sh
adb shell 'cat /proc/cmdline' > cmdline-test156.txt
adb push research/hardware-suspend/scripts/sleep-stage.sh /data/local/tmp/
adb shell 'sh /data/local/tmp/sleep-stage.sh'
```

不要设 `TB371FC_ALLOW_S2IDLE`。这一轮只看它打印的 class。

把 cmdline 交给：

```sh
python3 research/hardware-suspend/scripts/cmdline_matrix.py "$(cat cmdline-test156.txt)"
```

脚本若因缺少 `mem=4608M` 退出，先停。说明这份 cmdline 不是桌面成功镜像，不要拿去休眠。

## 2. 下一次开机

只用脚本打印的 `cmdline=`，也就是只少一个标记。打包进**新** recovery。Image 与 test-156 相同。

开机后再跑 `sleep-stage.sh`。只有 class 不再是 `BLOCKED_CPUIDLE_OFF`、人在机器旁边、并且 RTC 节点存在时，才允许：

```sh
TB371FC_ALLOW_S2IDLE=1 sh sleep-stage.sh
```

脚本自己写 15 秒 RTC 闹钟，然后 `echo freeze`。它不改看门狗，不改 `mem_sleep`。

## 3. 分级记录

| 级 | 做什么 | 通过 |
|---|---|---|
| 0 | 只读 cmdline / power / watchdog | 文件里有 `mem=4608M` |
| 1 | 电源键息屏再亮 | 背光灭又亮，不必进入 freeze |
| 2 | 按矩阵删一个标记后重跑 0 | 系统仍进桌面 |
| 3 | 允许的 15 秒 freeze | 回来后桌面还在 |

不要把 1 和 3 写成同一次成功。

## 4. 失败取证

- 没回来：等看门狗，确认 Fastboot 是 `HA1W0JA3`。
- 阶段一若打印 PON，保存原文。
- 不要打开 ramoops 当作唯一证据。test-133 已经说明这种 hard reset 不一定留下 ramoops。
- 面板若在息屏后触控消失：保存 `dmesg | grep -E 'panel_prepared|nvt_'`，不要改触控代码。

120Hz 试验和休眠试验不要用同一份 recovery。
