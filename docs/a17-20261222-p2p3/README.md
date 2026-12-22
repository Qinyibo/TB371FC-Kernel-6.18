> **公开归档说明**：本目录为 `Qinyibo/TB371FC-Kernel-6.18` `android-17` 分支的脱敏快照（对应 2026-12-22 11:50 北京时间基线）。私有开发仓 `Qinyibo/TB371FC-Kernel-Evolution` `exp/a17-qpr2-batch3` 对应提交：`4a35f89bb83e8b065ba174e7d35bee67313415bd`（W11/W12 内核补丁 0013/0014 与里程碑文档）、`9ed8be5ed4abe1ecf4d8cb82c098a40e56d8a68f`（P2/P3 补丁/收据/配置/脚本/文档）。私有仓中位于 `evidence/a17/p2p3-20261222/` 的内容在本目录直接展开为 `patches/ configs/ evidence/ docs/ logs/ scripts/`；完整最新基线快照见本目录 `BASELINE.md`。镜像与二进制本体不入库，仅记录长度与 SHA-256。

# TB371FC · 2026-12-22 P2/P3 增量：W11-DEVFREQ → W12-POGOFIX / V19 → V23-HALL

本目录归档 2026-12-22 09:24（W10-FINAL）之后、至 11:50 的连续增量成果（Antigravity/Gemini 会话 `37487d7c-c346-4d02-af34-43bcbcd80cd7`，原工作根 `E:\TB371FC-Repair-1219\live-1221-01a2965a-w08`）。所有文件为脱敏文本/记录快照（脚本中的路径、设备序列号已替换为占位符）；镜像本体不入库，仅记录长度与 SHA-256。

## 1. 最新实装基线（2026-12-22 11:50 +08:00）

| 分区 | 版本 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W12-POGOFIX** | 31,690,752 | `8227dc495c8965b80c679e15d92df3ce64d8982191ac310337a110b16352c688` |
| `vendor_a` | **V23-HALL** | 111,837,184 | `cd29371b0dea6fbef621b1942a8a0d37c4f58f60db5028a4427e6a1cf9d6546d` |
| `system_a` | S04-SHADE47 | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- 回退链：`boot_a` W12 → W11-DEVFREQ（`d0c482d6…`）→ W10-FINAL（`4995f8c0…`）→ W02（`e3380fad…`）→ W01 → K2；`vendor_a` V23-HALL → V22-NOLAUNCHBLUR（`3176091d…`）→ V21-MESA2633-ADPF2（`0431f661…`）→ V20（`2c4862c8…`）→ V19（`d0c11e2b…`）→ V18（`8c7bf659…`）。
- 备用 boot 文件：`w12-pogofix/boot-W12-POGOFIX-v2-140878e0.img`（离线修正 v2 id 头；实插磁吸键盘已验证 `status=0x03 online=1` 正常重绑）。

## 2. 里程碑摘要

### W11-DEVFREQ（boot，`0013-msm-gpu-devfreq-w11.patch`）
- 在 W10-FINAL（保留 `msm_mdss` 提前停扫描 + `dpu_kms` 清理）基础上仅改 `msm_gpu_devfreq.c`：`polling_ms 50→20`、`upthreshold 50→45`、`downdifferential 10→12`；`.config`/`Module.symvers` 与 W10-FINAL 逐字节一致，Build ID `bb4d1fbabd47f62a9c04bfd877e2a5ad49af79e1`。
- 与 V19/V20/V21 联测 10/10 次重启通过（`dt` 34.6–41.5 s），`power_v2_probe` 两次 `fails=0`，`schedutil` 等健康项正常。收据：`evidence/w11-v21-receipt.json`、`evidence/w11-v21-10boot.json`。

### V19-POWERV2 → V20-MESA2633 → V21-MESA2633-ADPF2（vendor）
- **V19-POWERV2**（`d0c11e2b8a1cf0f894da5e9f039dd51e4e06b3f8e9ed4e1dd548a32f469eb162`）：原生 PowerHAL V7 + ADPF 升级，新增/替换 `vendor/bin/hw/android.hardware.power-service.tb371fc`、`etc/powerhint.json`、`etc/init/power.tb371fc.rc`；支持 6 种模式、CPU+GPU `SessionHint`、`SYS_sched_setattr` uclamp、`ADPF_GPU`/`ADPF_GPU_HIGH`、`top-app` latency_sensitive=1；修复 `/proc` hidepid 拦截 ADPF 会话创建（`group system readproc` + `SYS_NICE`）。
- **V20-MESA2633**（`2c4862c86f527503937104c2ed0be5bbaadb96b09be1848fb4f7f4647a5b5322`）：Mesa 26.3.3，Adreno 650 上报 Vulkan 1.3.363 / 190 扩展，EGL 60 配置（RGBA8 15 / RGB565 15 / RGB10A2 15，CHOOSE8=RGBA_8888、CHOOSE10=RGBA_1010102）。
- **V21-MESA2633-ADPF2**（`0431f661392da9dcd856f5fd8c8c9b8521d775039d7ce56515fd5f324782ebf3`）：Pass 1/Pass 2 验证 PowerHAL/ADPF 正常、144/120/60 Hz 与 HDR `[2,3,4]` 420.0/0.323 nits 正常，`MISMATCH=0 / POWER_ERRS=0 / GL_VK_ERRS=0 / SMMU_FAULTS=0 / DPU_VBLANK=0`，无新增 tombstone。收据：`evidence/w11-v21-receipt.json`。

### V22-NOLAUNCHBLUR（vendor overlay，修复 #13 启动打断动画卡顿）
- 根因：`QuickstepTransitionManager.java:396,1410` 仅读 `config_enableAppLaunchBlur`（AOSP 默认 true）并忽略 `disable_window_blurs=1`，每次启动叠加全屏 `2944x1840` CLIENT 高斯模糊层。
- 最小修复：`TB371FCFramework_v22.apk`（12,703 B，`f38d245b…`）仅新增 `<bool name="config_enableAppLaunchBlur">false</bool>`，保留 144 Hz 默认刷新率、`config_enableUdcSysfsUsbStateUpdate=true`、`config_showNavigationBar=true` 与 `power_profile.xml`；通知栏/任务栏/SystemUI 模糊不受影响。
- 验收：V22（`3176091dbd6707a0bff7e2db24dfef08eae76488c67638612a67232371d186e1`，相对 V21 仅改 `overlay/TB371FCFramework.apk`）双轮 TWRP 回读一致，启动 `37.9 s`/干净重启 `42.4 s`；`IDMAP=STATE_ENABLED`、`SCRIM_FOUND=0`、`renderRate=144`；T1 run1 主线程 jank `1.78%→0.33%/0.56%`、run2 `0.71%→0.71%/0.00%`；T2 高频打断 `SF_MISSED 9→6`（残留仅 `LAUNCHER_APP_CLOSE_TO_HOME`）。收据：`evidence/v22-receipt.json`。

### W12-POGOFIX（boot，`0014-i2c-hid-w12-pogofix.patch`，修复开机默认鼠标光标/误判硬键盘）
- 三重根因：① 板载常电 POGO 桥接 MCU `13-0060`（`17EF:6175`, `wVersionID=0x0002`）未接键盘仍应答 i2c-hid 并上报 Report ID `0x06`（`inbuf[3]&1==0` 表示离线）；② 历史 `0003-pogo-detach.patch` 把 `llvm-objdump` 的十进制注释 `=6127` 误当 PID `0x6127`，导致 `17EF:6175` 的离线报告从不生效；③ 6.18.65 `hidinput_disconnect()` 不清 `HID_CLAIMED_INPUT`，`mt_touch_input_configured()` 清零 `app->mt_flags`，直接 `hidinput_disconnect/connect` 会无法重连或丢触控板能力位。
- 原生最小修复：匹配原厂 3 组 VID:PID（`17ef:6175`/`04f3:31a8`/`32cd:003a`）；改用 `device_release_driver()/device_attach()` 完整重跑 `mt_remove→mt_probe`；新增 `pogo_kb_ready` + `smp_mb()` + `pogo_kb_registered` 启动竞态保护与 `0→1` 边沿 `pm_wakeup_event`；不改 `hid-multitouch.c`。**注意：该补丁应用于已包含 `0003-pogo-detach.patch` 的 6.18 树**（见补丁上下文）。
- 验收：自测模块 `i2c-hid-selftest.ko` `0→1→0` 3 轮能力位逐位一致；正式 `W12-POGOFIX`（`8227dc495c8965b80c679e15d92df3ce64d8982191ac310337a110b16352c688`，31,690,752 B；相对 W11 仅改 ramdisk `lib/modules/i2c-hid.ko` `92b6fc3f→ed60b8f4`，module Build ID `a90b306f…`，48/48 `__versions` CRC 一致）Pass 1 `41.0 s`/Pass 2 `30.3 s`：捕获 `0x06 status=0x00 online=0` 后干净解绑，`POGO_NODES=0`、`HID_DRV=DETACHED`、`DUMPSYS_MOUSE_CNT=0`、无 `Sprite` 光标层；实插磁吸键盘已验证 `status=0x03 online=1` 自动重绑。收据：`evidence/w12-receipt.json`。

### V23-HALL（vendor multihal，修复 #HALL 磁吸保护套合盖/开盖）
- 根因：`#40` 清理移除旧守护进程 `tb371fc-hall-lid`（root + `dlopen("libandroid.so")`）后 `SW_LID` 输入设备缺失、`mLidState=LID_ABSENT`；霍尔传感器 `bu52053nvx`（`qti.sensor.hall_effect`, type `33171002`, `WAKE_UP`）本身正常（合盖 raw 0.00 / 开盖 raw 1.00）。
- 最小原生方案 `sensors-multihal-hall-lid.patch`：零新增守护进程、零 root、零 `dlopen`；在既有 `vendor.sensors-hal-multihal`（已具 `system/input/uhid/BLOCK_SUSPEND` 权限）内通过 `/dev/uinput` 创建 `TB371FC Hall Lid Switch`（`EV_SW/SW_LID`），保持 `bu52053nvx Wakeup` 常驻，按 `sensorType==33171002` 去重上报 `SW_LID=(raw<0.5)?1:0`，持 `ScopedWakelock`。
- `vendor_sepolicy.cil` 新增 1 条 `hal_sensors_default` 访问 `uhid_device_202704` 规则；二进制 `bin/hw/android.hardware.sensors-service.multihal` 254,112 B SHA-256 `453b2e576928b0904798aaf3c4d89b1d48970b53ca17a566606aef0ce8`。
- 验收：`V23-HALL`（`cd29371b0dea6fbef621b1942a8a0d37c4f58f60db5028a4427e6a1cf9d6546d`，111,837,184 B，700 节点 0 unlabeled，相对 V22 仅改 multihal 与 vendor_sepolicy.cil）双轮 TWRP 回读 + Pass 1 `29.9 s`/Pass 2 `34.9 s`：`SVCS=304`、`SENSORS_PID=605/585`、`POWER_PID=614/594`、`PPS=N`、`POLL=20`、`LS=1`、`VOL=9/15`、`IDMAP=STATE_ENABLED`、`JDSP=6`、`hdr10plus=true`、`SEPOLICY_RULE=1`、`AVC_HALL=0`、无新增 tombstone；Pass 2 捕获 **6 轮连续 SLEEP/WAKE**：`raw=0.00 -> SW_LID=1` 后 1 ms `SLEEP reason=lid_switch`，`raw=1.00 -> SW_LID=0` 后 `WAKE reason=WAKE_REASON_LID`，最终 `mLidState=LID_OPEN`、`mWakefulness=Awake`。收据：`evidence/v23-receipt.json`。
- **待办/边界**：待机主确认日常开合盖体感及**长时间 s2idle 深睡后开盖唤醒（未测）**；`#47` 真实镜像投屏三阶段人工复核、`#10C` PPS `enable=N` 保持。

### 机主阶段签收文档
- `docs/P2-20261222.md`：图形/多媒体（#17/#23/#24/#21/#22/#20/#15）按机主意见暂结，保留原验证范围与未测说明；`docs/P3-20261222.md`：P3 外设/硬件除 `#HALL` 外全部打勾暂结。`queue.json` 更新见 `BASELINE.md` 与 `docs/`。

## 3. 复现与接手

- 内核补丁：`patches/0013-msm-gpu-devfreq-w11.patch`（在 W10 基线上应用）、`patches/0014-i2c-hid-w12-pogofix.patch`（在已含 `0003-pogo-detach` 的树上应用）。构建脚本 `scripts/build_w11_devfreq.sh`、`scripts/build_w12_hid.sh`，封装 `scripts/pack_w11_devfreq.py`、`scripts/pack_w12_pogofix.py`；日志 `logs/w11devfreq-kbuild.log`、`logs/w12-build.log`。
- 供应商侧：`scripts/build_power_v2.sh`/`pack_v19_power.sh`、`build_mesa_2633.sh`/`pack_v20_mesa.sh`、`pack_v21_final.sh`、`build_v22_rro.sh`/`pack_v22_rro.sh`、`build_sensors_hall.sh`/`make_hall_patch.py`/`pack_v23_hall.sh`、`flash_vendor_twrp.py` 及 `flash_*.py`；配置文件 `configs/powerhint.json`、`configs/power.tb371fc.rc`。
- 所有脚本均为原机 as-run 脱敏快照（占位符 `<PROJECT_ROOT>`、`<ACK_BUILD_ROOT>`、`<ACK10A_BUILD_ROOT>`、`<ANDROID_SDK>`、`<DEVICE_SERIAL>` 等），需按本机路径/授权替换后使用；镜像/二进制本体不入库。
- 文件来源/字节/哈希见 `INDEX.csv`。

## 4. 尚未完成/不支持外推

- `#HALL` 需机主主观确认与长睡（s2idle）后开盖唤醒验证；`#47` 真实镜像投屏、`#10C` PPS 维持原状态；`Launcher3` 仍未创建活跃 ADPF `HintSession`、`3×` 高频打断残留 `LAUNCHER_APP_CLOSE_TO_HOME` 超帧、瞬态任务栏 ~50px 偏移为独立 Launcher3 行为；历史 F2FS 受损两包等未动。
- 正式统一构建 `src.id`/`code.sha256` 等锁定清单仍未刷新（与 W10 相同，需两次独立 clean build 后更新）。
