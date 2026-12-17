# TB371FC R108 recovery 第一阶段跳转 6.18

**第一次跳转的结果是平板整机重启，6.18 没有出 USB 串口。** 第一阶段沿用 [加载检查](2026-11-20-tb371fc-r108-recovery-load-check.md) 的 4.19 内核、原 DTB/DTBO 和 6.18 USB2 载荷，只在 initramfs 里把 `load-check` 切到 `--handoff`。

## 跳转流程

`scripts/tb371fc-r108-kexec-load-check.sh --handoff` 的顺序如下。

1. 载荷哈希通过后，执行 `kexec -c -l`，确认 `kexec_loaded=1`。
2. 最多等 45 秒，直到主机把 CDC ACM 配置为 `configured`，超时就卸载载荷并退出。
3. 串口报告 `handoff armed`，12 秒后清空 gadget 的 `UDC` 断开 USB，再等 2 秒执行 `kexec -e`。
4. 如果 `kexec -e` 返回，重新绑定 `a600000.dwc3`，卸载载荷并报告返回码。

`scripts/test-tb371fc-r108-kexec-load-check.py` 在宿主机模拟 sysfs、configfs 和 `kexec`，覆盖加载卸载、哈希错误、已有载荷、加载失败、跳转、跳转返回、主机未配置、断开前丢失连接、无看门狗节点和非法参数。

## 2026-11-21 第一轮真机

镜像 `tb371fc-r108-kexec-handoff.img`，85,442,560 B，SHA256 `746a459f0d34f243e7c70bf4146cca8aa35be7b34fc651273ab8fff9650aa4c7`。刷写前 R5 A 槽的 `recovery_a`、`vbmeta_a`、`dtbo_a` 与回退档案 3/3 一致，Fastboot 确认 `current-slot=a`、`unlocked=yes`、`partition-size:recovery_a=0x6400000`。只写入 `recovery_a`。

```text
[    1.586314] TB371FC-R108-STAGE1: CDC ACM bound to a600000.dwc3
[    3.171225] TB371FC USB gadget report: 6.18 diagnostic kexec_loaded=1
[    3.171680] TB371FC USB gadget report: 6.18 handoff armed: disconnecting USB and executing kexec in 12 seconds
```

主机观察到第一阶段 USB 按时断开。之后 6.18 的 `TB371FC-LINUX618-DIAG` 没有枚举。断开约 38 秒后 `TB371FC-R108-STAGE1` 重新出现，内核时间从 1.58 秒重新计时，说明整机重启后又进入了 recovery，并非 `kexec -e` 返回。recovery 每次启动都会再次跳转，形成循环。

用户按键进入 Fastboot 后刷回原 TWRP（`2fb51812…`），TWRP 中读取三个分区哈希后重启。ADB 确认 `sys.boot_completed=1`、`OPD2413_16.0.0.210(CN01)`、A 槽、`4.19.325-perf+ #50`，`recovery_a`、`vbmeta_a`、`dtbo_a` 与试验前 3/3 一致。[真机日志](2026-11-21-tb371fc-r108-kexec-handoff-device.log)

## 重启原因与下一版

R108 的 `watchdog_v2` 已内建，R5 DTB 中 `qcom,wdt@17c10000` 的 bark 为 11,000 ms，驱动把 bite 设为 bark 加 3 秒。跳转离开 4.19 后没有人再喂狗，约 14 秒后会复位，和观察到的时序吻合。6.18 诊断命令行没有 `panic=`，6.18 自身出错一般会停住。

下一版跳转前通过 `/sys/bus/platform/drivers/msm_watchdog/*/disable` 关闭看门狗并回读确认，在 USB 仍连接时报告结果。无法关闭时取消跳转并卸载载荷。R5 DTB 与 6.18 DTB 都没有 ramoops 预留区，持久日志需要另行选定两边都不使用的内存，留作后续。

## 第二轮真机：sysfs 关闭看门狗

镜像 `tb371fc-r108-kexec-handoff-wdt.img`，85,442,560 B，SHA256 `884ac5680b1c931790a5f970c0283169ce0fe758f4a838dff6a08ca7913fe9ac`，只改动 initramfs 中的 `load-check`。

```text
[    3.169450] TB371FC USB gadget report: 6.18 diagnostic kexec_loaded=1
[    3.170343] TB371FC USB gadget report: 6.18 handoff cancelled: MSM apps watchdog could not be disabled
[    3.179519] TB371FC USB gadget report: 6.18 diagnostic kexec_loaded=0 after unload
```

写入 `disable` 时驱动先调用 `SCM_SVC_SEC_WDOG_DIS`，调用失败即返回 `-EIO`，推测 R5 的 TrustZone 拒绝了该请求。脚本按设计取消跳转并卸载载荷。第一阶段随后稳定运行超过 2 分钟，4.19 驱动持续喂狗。用户进入 Fastboot 后刷回 TWRP，回到 R5 并 3/3 核验。

## 第三轮真机：不启动看门狗

`--handoff` 封装在 recovery 命令行追加 `watchdog_v2.enable=0`，`watchdog_v2` 探测时返回 `-ENODEV`，4.19 不再启动 apps 看门狗。`load-check` 在 `/proc/cmdline` 中确认该参数后才继续，sysfs 关闭失败时把 4.19 的看门狗日志发到串口。`--load-only` 命令行不变。镜像 `tb371fc-r108-kexec-handoff-wdt-off.img`，85,438,464 B，SHA256 `659b595567112f24baf96a7a380925df73c1fe489ae3890bba63b7eda3aceff2`，两次封装一致。

```text
[    3.287830] TB371FC USB gadget report: 6.18 diagnostic kexec_loaded=1
[    3.289792] TB371FC USB gadget report: 6.18 handoff: MSM apps watchdog not started (watchdog_v2.enable=0)
[    3.289836] TB371FC USB gadget report: 6.18 handoff armed: disconnecting USB and executing kexec in 12 seconds
```

USB 按时断开后观察 150 秒，平板没有复位，第一阶段也没有重新出现，6.18 的 `TB371FC-LINUX618-DIAG` 没有枚举。第一轮的重启由 4.19 apps 看门狗造成。6.18 停在 USB gadget 就绪之前，具体位置未知。用户长按进入 Fastboot 后刷回 TWRP，回到 R5 并 3/3 核验。[第二、三轮日志](2026-11-21-tb371fc-r108-kexec-handoff-v2-v3-device.log)

下一步给 6.18 加持久日志，需要在 R5 与 6.18 两份设备树中选定同一段双方都不使用的内存作 ramoops，由 4.19 第一阶段在下一次启动时读出并发到串口。
