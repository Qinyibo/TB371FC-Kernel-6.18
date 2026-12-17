# TB371FC 无人值守接管与源码重建总结 · 2026-11-28

工作分支为 `exp/linux618-source-rebuild`。历史实机基线来自
[v37 与回退记录](23-2026-11-27-UFS-PHY-ISOLATION.md)。

## B2 测试后的历史状态与恢复记录

- 目标设备：`<DEVICE-SERIAL>`（`product: spinel`，`current-slot: a`，`unlocked: yes`）。
- 当前位置：停留在 `b2` Stage-1（`COM3`，`USB\VID_1D6B&PID_0104\TB371FC-R108-STAGE1`）140 秒循环重启中——未变砖，`misc` 分区仍保留 `fastboot reboot recovery` 留下的 `boot-recovery` BCB。因 `b2` Stage-2 在 USB CDC 就绪前触发硬件复位，Stage-1 无按键回退接口。
- **当时记录的恢复步骤**：
  1. 设备处于 140 秒重启周期（或长按电源键触发重启）时按住**音量减**进入 Fastboot，确认 `fastboot devices` 显示 `<DEVICE-SERIAL> fastboot`。
  2. 刷回已验证的原厂 TWRP 备份（`104,857,600` 字节，SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`）：
     ```powershell
     fastboot -s <DEVICE-SERIAL> flash recovery_a <HOST-HOME>\Documents\Codex\2026-11-20\new-chat-6\outputs\tb371fc-overnight-20261128\run-a-001\recovery-original.img
     fastboot -s <DEVICE-SERIAL> reboot
     ```
  3. 首次重启会进入原厂 TWRP 以自动清除 `misc` `boot-recovery` BCB；等待出现 ADB `recovery` 后执行 `adb -s <DEVICE-SERIAL> reboot`，即可正常进入 ColorOS 16（`OPD2413_16.0.0.210(CN01)`）。

## 结果分级总览

| 项目 | 验证等级 | 关键结论与指纹 |
| --- | --- | --- |
| `<DEVICE-SERIAL>` 原厂基线与备份 | `VERIFIED_ON_DEVICE` | `OPD2413_16.0.0.210(CN01)`、`_a`、已 root ADB；实机采集 `recovery_a` 与备份一致（SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`） |
| 临时模块 `tb371fc_pon_fastboot.ko` | `VERIFIED_ON_DEVICE` | 在 Profile A Stage-2 动态上传并 `insmod`（SHA-256 `a91213a7b18fb722ba85a8c338f13ce6aa4613bcc198bdeaddd189c44d2920b3`），测得 PM8150 `0x088f` 原值为 `0x00`、改写为 `0x04` 后 `reboot` 免按键进入 Fastboot |
| Profile A2 (`tb371fc-m1-a2.img`) | `VERIFIED_ON_DEVICE` | SHA-256 `025be9dbfeb9b65ebd90ee69080b7f9b5b64b76b1e048a2de8cc769cb9425980`（74,350,592 B）。八核在线（`0-7`）、UFS 六 LUN（`sda`–`sdf`）、`CONFIG_WATCHDOG_SYSFS=y` 激活硬件看门狗（`hardware watchdog armed`）、`pmic@0/pon@800` + 120s `start_autoreturn` 通过 `/bin/tb371fc-reboot` 免按键返回 Fastboot |
| Profile B2 (`tb371fc-m1-b2.img`) 运行期采集 | `VERIFIED_ON_DEVICE` | Stage-1 采集完整 `r108-runtime.dtb`（972,768 B，SHA-256 `28d75a33434590abad69ec9a5cf3d627492ade0d07c079f9cc8b230440db26d3`，25 份副本一致）与 `r108-iomem.txt`（10,584 B，SHA-256 `df115f7f66491efac1476721e4ba2c350b7f884deb749c349152226b9bf48cf0`） |
| Profile B2 Stage-2 回归定位 | `VERIFIED_ON_DEVICE` | SHA-256 `737852b0ec0e4e35871f083e0cdf518b33ce05503ad4dce7c6438a5c74c55474`。`diff a2/board.dts b2/board.dts` 确认与 `a2` 唯一差异为 TLMM `gpio-reserved-ranges = <0x28 0x04>` + `wakeup-parent = <&pdc>`；`kexec -e` 后在 CDC 就绪前硬复位（`STOP_DEVICE_OFFLINE`） |
| Profile `full` (`tb371fc-m1-full.img`) | `BUILD_ONLY` | SHA-256 `ec27e00632bf5d96de960139e1276187581fdc9d51cea89a2cce8a3fe3427d14`（74,350,592 B）。基于实机 `r108-runtime.dtb` 与 `r108-iomem.txt` 审计得可用 RAM `7,702,966,272` B（约 7.17 GiB），`kexec` 窗口 `0xa4000000..0xae1fffff`，通过 repeat-pack 与 `verify-tb371fc-linux618-source.py` |
| Unified M2 CDC (`tb371fc-m2-unified.img`) | `BUILD_ONLY` | SHA-256 `7ee28edeaa123422a8b8dc20bbe9d733e326c8ad45eb7a27f151cadbd7270cd4`（75,190,272 B）。同一次构建产出 `Image` + `Module.symvers`（`75210f59...`）+ `1,370` 个 `.ko` 模块 |
| M2 Linux 6.18.64 (`m2-linux`) | `BUILD_ONLY` | `build.sha256` 全量 1,389 项（含 `1,375` 个 `.ko` 模块与 10 份 DTB）通过 `sha256sum -c`；`Image` `615024ac1933f04589706e912b31f2ccd0a5d1d9f4ff50504b4d887b19aef04b` |
| M2 Android 16 (`m2-android16`) | `BUILD_ONLY` | 补齐 `CONFIG_SECURITY_NETWORK=y` 使 `CONFIG_SECURITY_SELINUX=y` 生效；`build.sha256` 全量 1,386 项（含 `1,372` 个 `.ko` 模块、10 份 DTB、BinderFS/PSI/BPF/EROFS/F2FS/ZRAM/DM-Verity/Userfaultfd）通过；`Image` `b37647d7d7fac26de0eb947e68a56bddba4c0824789b5b5945d878b20ea39407` |
| Audio (`tfa9894` + `qdsp6`) | `BUILD_ONLY` | 基于 `tfa98xx_QS.cnt`（`a3f64160...`）与 `TB371FC-6.12@d157b927` 构建通过 `build.sha256`：`snd-soc-tfa98xx.ko`（`04561b6c...`，含 `of:N*T*Cnxp,tfa9894` 与 MTP guard）、`snd-soc-sm8250.ko`（`f1abc97f...`） |

## 本轮核心源码修复与发现

1. **硬件看门狗 sysfs 激活**：`configs/tb371fc-linux618-unattended.config` 增补 `CONFIG_WATCHDOG_SYSFS=y`（并在 `scripts/build-tb371fc-linux618-source.sh` 校验），`a2` 实机日志确认 `hardware watchdog armed`。
2. **PM8150 `pon@800` 最小 DTS 与 `PON_SOFT_RB_SPARE` 实证**：`sm8250-lenovo-tb371fc.dts` 未包含 `pm8150.dtsi`，原 `&pon` 节点不存在。已在 `scripts/prepare-tb371fc-kexec-memory.py`（`--pon-bootloader`）中直接于 `&spmi_bus` 下定义最小 `pmic@0/pon@800`（`qcom,pm8998-pon`，`mode-bootloader = <2>`）。`a2` 实机已验证 `/bin/tb371fc-reboot` 自动返回 Fastboot。
3. **`misc` BCB `boot-recovery` 行为**：在 `a` 实机验证 `PM8150 0x088f` 重启前原值已是 `0x00`，说明 `fastboot reboot` 之所以再次进入 `recovery_a`，是因为 `fastboot reboot recovery` 向 `misc` 写入了 `boot-recovery` 且自定义 R108/6.18 ramdisk 不清理 BCB；刷回原厂 TWRP 启动一次即可无损清除。
4. **Windows CDC 工具链与实机 FDT 解析修复**：
   - `scripts/run-tb371fc-unattended.py` 新增 `--android-build`（支持 ColorOS 16 `OPD2413_16.0.0.210(CN01)`），`su -c 'dd ... 2>/dev/null'` 消除 83 字节 stderr 污染，兼容 Windows `pyserial` 空 `serial_number`，并过滤残留 Stage-1 报文及补齐触发串口 `flush`。
   - `scripts/push-tb371fc-module.py` 兼容 Windows `pyserial` 空 `serial_number`。
   - `scripts/prepare-tb371fc-kexec-memory.py` 改为直接枚举 `/reserved-memory`，避开 DTC 1.7.0 对实机 ABL `/firmware` 节点运行 `fdtget -l /` 返回非零码的兼容性问题。
5. **Android 16 SELinux 依赖补齐**：在 `configs/tb371fc-linux618-android16-mainline.config` 增补 `CONFIG_SECURITY_NETWORK=y`，确保 `olddefconfig` 完整保留 `CONFIG_SECURITY_SELINUX=y`。

## B2 测试后拟定的验证步骤

1. 将 `<40 4>` 与 `wakeup-parent` 拆分为单变量测试：保留 `<40 4>` 但去掉 `wakeup-parent`，确认 `b` 能否过 TLMM probe 并完成 `full` / `m2-unified` 在线模块加载。
2. 在 R108 Stage-1（4.19）140 秒安全定时器兜底路径或串口会话中评估增加 PON bootloader 逃生机制（或仅在确认 Stage-2 稳定后再测试窄 TLMM 档位），避免 Stage-2 早期复位后循环停留在 Stage-1。

## 早间真机复验

这些日志记录了同一测试机在北京时间 08:45:19 返回 Fastboot。后续 GPIO 验收和系统恢复见下节。

| 候选 | 镜像 SHA-256 | 真机结果 |
| --- | --- | --- |
| full-safe | 374810f0e7703590fbe47a6810bc3bcddcaee370d8f049c4cc181d6c99b66c41 | Stage-1 串口指令免按键回 Fastboot。Stage-2 使用约 7.17 GiB RAM，八核在线、六个 UFS LUN、硬件看门狗已激活，重复读取 boot_a 首 4 KiB 得到相同哈希，随后回 Fastboot。 |
| m2-unified-safe | 6bad3b19f06f101006c812f7f983739b50e5eba416c743b7df1a22b478fd9fd8 | 通过 USB CDC 在线加载四个模块，lsmod 均为 Live，随后回 Fastboot。 |

两组候选使用保守的 TLMM `<0 180>` 并移除 `wakeup-parent`。四个模块为 `mm8013`、`tb371fc_ktz8866`、`panel_novatek_nt36523` 和 `nt36523_ts`。本轮验收覆盖模块加载与初始化返回，显示、背光、触控和电量计仍需验证驱动绑定及外设实际功能。Android 16 内核和音频产物仍处于构建验收阶段。

GPIO 探测队列在检测自动回 Fastboot 时超时。复查时 6.18 的 USB CDC 仍在线并响应，日志包含 GPIO 117 的请求错误，随后通过串口返回 Fastboot。此次结果尚未确定安全的 GPIO 保留范围。

- [full-safe 真机日志摘录](../../host-work/outputs-raw/tb371fc-linux618-antigravity-20261128/full-safe.log)
- [M2 在线模块日志](../../host-work/outputs-raw/tb371fc-linux618-antigravity-20261128/m2-unified-safe.log)
- [TLMM 探测及回程日志摘录](../../host-work/outputs-raw/tb371fc-linux618-antigravity-20261128/tlmm-probe.log)

### 11-28 GPIO 隔离验收

GPIO 28、29、30 单独放开均复位，31–32 同时放开也复位。最终候选以十进制 `<28 4>` 保留 GPIO 28–31，保持 PDC `wakeup-parent`。`fdtget -tx` 对同一组值输出 `1c 4`。候选真机确认 TLMM probe、CDC、八核、六个 UFS LUN、两次一致的 `boot_a` 首 4 KiB 读回及硬件看门狗。独立从 recovery 镜像提取第二阶段 DTB，核对约 7.17 GiB RAM、TLMM/PDC 及 UFS 节点。源码候选的 DTB 验证也通过。

北京时间 09:17，原 TWRP 已恢复，平板回到 ColorOS 16 `OPD2413_16.0.0.210(CN01)` 的 A 槽。`recovery_a` 回读哈希与同机备份一致。

同机 R108 日志显示天马 NT36532 面板成功绑定。下一轮采用天马面板路径，先验双 DSI/背光及可见测试图，再验触控事件。

[GPIO 验收与恢复日志](../../host-work/outputs-raw/tb371fc-linux618-antigravity-20261128/tlmm-28-4-and-restore.log)

## M2 天马显示候选

原厂 R108 启动记录确认本机绑定 `qcom,mdss_dsi_panel_spinel_tianma_nt36532_dsc_3k_video`。Tianma 档沿用完整 RAM、GPIO 28–31、UFS、USB CDC 和 PON 回退，单独启用双 DSI / DSC 与 KTZ8866 背光，禁用继承的 simple framebuffer 节点。默认构建继续走诊断配置。该次交接完成了源码和离线校验。后续构建、打包和真机结果见[天马显示交接](25-2026-11-28-TIANMA-DISPLAY-HANDOFF.md)。

```bash
TB371FC_SOURCE_PROFILE=full TB371FC_SOURCE_M2=1 TB371FC_SOURCE_DISPLAY=tianma \
TB371FC_PON_BOOTLOADER=1 bash scripts/build-tb371fc-linux618-source.sh \
    "$linux_reference" "$runtime_dtb" "$runtime_iomem" "$run_parent/m2-tianma"
```

沿用本文件的 recovery 打包入口和同次构建的 `modules.sha256`，先通过 CDC 加载 `tb371fc-ktz8866.ko`，再加载 `panel-novatek-nt36523.ko`。使用 `shell dmesg` 检查双 DSI、面板和背光实际绑定，结合屏幕可见输出和亮度变化判定。触控和 Adreno 后续各自验收。
