# TB371FC 最近状态 · W12-POGOFIX / V23-HALL / S04-SHADE47 · 2026-12-22T11:50+08:00

- `boot_a` **W12-POGOFIX**，`31690752 B`，`8227dc495c8965b80c679e15d92df3ce64d8982191ac310337a110b16352c688`（回读一致，未动；离线已备修正 `v2 id` 的 `w12-pogofix/boot-W12-POGOFIX-v2-140878e0.img`，实插磁吸键盘已验证 `status=0x03 online=1` 正常重绑）。
- `vendor_a` **V23-HALL**，`111837184 B`，`cd29371b0dea6fbef621b1942a8a0d37c4f58f60db5028a4427e6a1cf9d6546d`，`live-1221-01a2965a-w08/v23-hall/vendor-V23-HALL-cd29371b.img`（700 节点，0 unlabeled，可复现构建；相对 `V22` 仅改 `bin/hw/android.hardware.sensors-service.multihal` `254112 B` `453b2e576928b0904798aaf3c4d89b1d48970b53ca17a566606aef0ce8` 与 `etc/selinux/vendor_sepolicy.cil` 新增 1 条 `hal_sensors_default` 访 `uhid_device_202704` 规则）。直接回退链：`V22-NOLAUNCHBLUR`（`3176091dbd6707a0bff7e2db24dfef08eae76488c67638612a67232371d186e1`）→ `V21-MESA2633-ADPF2`（`0431f661...`）。
- `system_a` **S04-SHADE47**，`1329352704 B`，`79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd`（回读一致，未动）。
- **#HALL 磁吸保护套锁屏/开盖亮屏原生修复（`V23-HALL`）**：
  - 根因：`#40` 清理时移除了旧守护进程 `tb371fc-hall-lid`（曾以 `root` `dlopen("libandroid.so")`），导致 `SW_LID` 输入设备缺失、`mLidState=LID_ABSENT`；平板霍尔传感器 `bu52053nvx`（`qti.sensor.hall_effect`, `33171002`, `WAKE_UP`）本身工作正常，实测合盖 `raw=0.00`、开盖 `raw=1.00`。
  - 最小原生方案（`live-1221-01a2965a-w08/v23-hall/sensors-multihal-hall-lid.patch`）：零新增守护进程、零 `root`、零 `dlopen("libandroid.so")`，直接在 `vendor.sensors-hal-multihal`（既有 `system`/`input`/`uhid`/`BLOCK_SUSPEND`）内通过 `/dev/uinput` 创建 `"TB371FC Hall Lid Switch"`（`EV=21, SW=1`），保持 `bu52053nvx Wakeup` 常驻启用，在持有 `ScopedWakelock` 时按 `sensorType == 33171002` 去重上报 `SW_LID = (raw < 0.5f) ? 1 : 0`。
- **双轮实机验收通过（TWRP 精确回读 + Pass 1 `29.9s` + Pass 2 干净重启 `34.9s`）**：
  - `BOOT/VENDOR/SYSTEM/MH` SHA 全一致、`SLOT=0/1`、`SVCS=304`、`SENSORS_PID=605/585`、`POWER_PID=614/594`、`PPS=N`、`POLL=20`、`LS=1`、`VOL=9/15`（保留机主原音量）、`IDMAP=STATE_ENABLED`、`JDSP=6`、`hdr10plus=true`、`SEPOLICY_RULE=1`、`AVC_HALL=0`、`SENSOR_ERRS=`、无新增 tombstone（最新仍为 `tombstone_06 2026-12-21 14:56`）。
  - Pass 2 实时捕获 **6 轮连续 `SLEEP/WAKE` 切换**（`03:49:27.854` ~ `03:49:47.066 UTC`，即 `11:49:27`–`11:49:47+08:00`）：`16:49:27.853 SST tb371fc hall: raw=0.00 -> SW_LID=1` → 1 ms 后 `SLEEP reason=lid_switch`；`16:49:30.299 SST raw=1.00 -> SW_LID=0` → `WAKE reason=WAKE_REASON_LID`；最终 `mLidState=LID_OPEN`、`mWakefulness=Awake`、`<WIFI_SSID>` `<LAN_IP>` `1200Mbps` `lostTxPackets=0`。
- **待机主确认与既有阻塞项**：待机主确认日常开合盖体感与长时间 `s2idle` 深睡后开盖唤醒（未测）；`#47`（缺真实镜像投屏三阶段复现验收）与 `#10C`（PPS 维持 `enable=N`）仍保持原状态。收据：`live-1221-01a2965a-w08/v23-hall/v23-receipt.json`。

## 此前 · W12-POGOFIX / V22-NOLAUNCHBLUR / S04-SHADE47 · 2026-12-22T11:05+08:00

- `boot_a` **W12-POGOFIX**，`31690752 B`，`8227dc495c8965b80c679e15d92df3ce64d8982191ac310337a110b16352c688`，`live-1221-01a2965a-w08/w12-pogofix/boot-W12-POGOFIX-8227dc49.img`（可复现构建，`196` 项 ramdisk 相对 `W11-DEVFREQ` 唯一差异为 `lib/modules/i2c-hid.ko` `92b6fc3f... → ed60b8f4...`，Build ID `a90b306f4595b1db78899fcfc75c429987b449ff`，`48/48` `__versions` CRC 一致，零诊断参数）。直接回退链：`W11-DEVFREQ`（`d0c482d6e8c4da89b9bd97ec3e44f2b38fc5b4ed7504bc4246329b696e45e952`）→ `W10-FINAL`（`4995f8c0...`）→ `W02`（`e3380fad...`）→ `W01`（`e10d2031...`）→ `K2`（`df6d1f83...`）。
- `vendor_a` **V22-NOLAUNCHBLUR**，`111783936 B`，`3176091dbd6707a0bff7e2db24dfef08eae76488c67638612a67232371d186e1`（回读一致，未动）。
- `system_a` **S04-SHADE47**，`1329352704 B`，`79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd`（回读一致，未动）。
- **开机默认显示鼠标光标、误判已连接硬键盘根因与原生修复（`W12-POGOFIX`）**：
  - **三重根因实证**（反汇编原厂 `spinelu_mp_user` `4.19` `recovery_a.img` `0xc33c58..0xc33dd8` + 实机 `i2c-13` trace + 审核 `6.18.65` `hid-input.c`/`hid-multitouch.c`）：
    1. `13-0060`（`keyboard@60`）为板载常电 POGO 桥接 MCU（`17EF:6175`, `wVersionID=0x0002`），未接键盘时仍应答 `i2c-hid` 并主动上报 `Report ID 0x06`（`[09 00 06 00 0d 00 00 b3 0f]` / `b2 0f`，`inbuf[3] & 1 == 0` 表示离线，`inbuf[7..8]` 为 `adc_value` 仅打日志）。
    2. 历史 `0003-pogo-detach.patch` 误将 `llvm-objdump` 中 `VID 0x17ef` 的十进制注释 `=6127` 写成了 `product == 0x6127`，导致 `17EF:6175` 的 `0x06` 离线报告被完全忽略，始终注册 `Touchpad`/`Keyboard`/`Consumer Control`。
    3. `6.18.65` 中 `hidinput_disconnect()` 不清零 `HID_CLAIMED_INPUT`，且 `mt_touch_input_configured()` 第 1470 行清零 `app->mt_flags`，旧补丁直接调 `hidinput_disconnect()/hidinput_connect()` 会导致断连后永不重连、或重连后丢失 `INPUT_PROP_POINTER`/`ABS_X,Y`/多指工具位（`PROP=5→4`, `KEY=e420→400`, `ABS=260800000000003→260800000000000`）。
  - **原生最小修复**（`live-1221-01a2965a-w08/w12-pogofix/i2c-hid-w12-pogofix.patch`）：匹配原厂 3 组 VID:PID（`17ef:6175` / `04f3:31a8` / `32cd:003a`）；改用 Linux 原生 `device_release_driver(&hid->dev)` / `device_attach(&hid->dev)` 完整重跑 `mt_remove → mt_probe`；补齐 `pogo_kb_ready` + `smp_mb()` + `pogo_kb_registered` 启动竞态保护与 `0→1` 边沿 `pm_wakeup_event`；移除无用参数且零改动 `hid-multitouch.c`。
- **实机验证（3 轮往返自测 + 正式镜像 Pass 1 / Pass 2 双轮通过）**：
  - 临时自测模块 `i2c-hid-selftest.ko` 实机 `0→1→0` ×3 轮：`Touchpad`（`PROP=5`, `KEY=e420 30000...`, `ABS=260800000000003`）、`Keyboard`、`Consumer Control` 全部能力位与原版逐位一致，零 `WARNING`/报错。
  - 正式 `W12-POGOFIX` 首启 `41.0s` / Pass 2 干净重启 `30.3s`：均在 `3.173–3.178s` 捕获 `0x06 status=0x00 online=0` 并在注册完成 `4.5–9.3ms` 后干净解绑 `hid-multitouch`；`POGO_NODES=0`、`HID_DRV=DETACHED`、`I2C_DRV=i2c_hid_of`、`IRQ 228: 5`、`DUMPSYS_MOUSE_CNT=0`、无 `Sprite` 光标层、`POGO_PARAMS=NONE`；`BOOT_SHA`/`VENDOR_SHA`/`SYSTEM_SHA`/`FW_RRO_SHA` 全一致、`SLOT=0/1`、`SVCS=304–305`、`hdr10plus=true`（`420.0/0.323 nits`）、`STATE_ENABLED`、`POLL=20`、`LS=1`、`PPS=N`、`JDSP=3`、`VOL=1/15`、无新增 tombstone、零 `i2c_hid`/`hid-multitouch` 错误（`DMESG_ERRS` 仅命中既有 `fs/debugfs/file.c:1078` ×2、`secilc`、`eBPF` 告警）。
- **待现场人工确认**：目前未接实体键盘，仍需机主实插磁吸键盘确认 `0x06 status=0x01` 自动重绑（`rc=1`）、打字与多指触控板手感及拔离清理；另注当前 `default_input_method` 为 `com.android.inputmethod.latin/.LatinIME`（`doubaoime` 已启用且此前居于 `input_methods_subtype_history` 首位，本次未擅改）。收据：`live-1221-01a2965a-w08/w12-pogofix/w12-receipt.json`。

## 此前 · W11-DEVFREQ / V22-NOLAUNCHBLUR / S04-SHADE47 · 2026-12-22T10:47+08:00

- `boot_a` **W11-DEVFREQ**，`31674368 B`，`d0c482d6e8c4da89b9bd97ec3e44f2b38fc5b4ed7504bc4246329b696e45e952`（回读一致，未动）。
- `vendor_a` **V22-NOLAUNCHBLUR**，`111783936 B`，`3176091dbd6707a0bff7e2db24dfef08eae76488c67638612a67232371d186e1`，`live-1221-01a2965a-w08/v22-nolaunchblur/vendor-V22-NOLAUNCHBLUR-3176091d.img`（700 节点，0 unlabeled，可复现构建；相对 `V21` 唯一差异为 `overlay/TB371FCFramework.apk` `12703 B` `f38d245be9e2a233955746033495be24ffcdedb30cf818a0aaf2521a4f7cf6c6`）。直接回退链：`V21-MESA2633-ADPF2`（`0431f661392da9dcd856f5fd8c8c9b8521d775039d7ce56515fd5f324782ebf3`）→ `V20`（`2c4862c8...`）→ `V19`（`d0c11e2b...`）→ `V18`（`8c7bf659...`）。
- `system_a` **S04-SHADE47**，`1329352704 B`，`79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd`（回读一致，未动；`surfaceflinger` `c3f29627...`、`libgui.so` `deaa951d...`）。
- **#13 应用启动打断动画卡顿根因与原生修复（`V22-NOLAUNCHBLUR`）**：
  - 根因：`QuickstepTransitionManager.java:396,1410` 仅读取 `com.android.internal.R.bool.config_enableAppLaunchBlur`（AOSP 默认 `true`）并忽略 `disable_window_blurs=1`，导致每次应用启动叠加全屏 `2944x1840` `CLIENT` 合成高斯模糊层 `App launch background scrim`（`backgroundBlurRadius=21`）。
  - 最小修复：在 `TB371FCFramework_v22.apk` 仅新增 `<bool name="config_enableAppLaunchBlur">false</bool>`，完整保留 `config_defaultPeakRefreshRate=144`、`config_defaultRefreshRate=144`（注：WSL 源码树缺失此项，后续禁直接由源码重编覆写）、`config_enableUdcSysfsUsbStateUpdate=true`、`config_showNavigationBar=true` 与原 `power_profile.xml`，且通知栏/任务栏/SystemUI 模糊不受影响。
- **双轮严格验收（刷机 `37.9s` + Pass 1 + 干净重启 `42.4s` Pass 2，均通过）**：
  - `IDMAP`：`STATE_ENABLED`，`0x01110192 -> 0x7f010000 (bool/config_enableAppLaunchBlur)` 及刷新率/`power_profile` 全量映射；`renderRate=144.00 Hz`、`hdr10plus=true`、`420.0/0.323 nits`；启动期间 **`SCRIM_FOUND=0`**。
  - 启动+`140ms`打断+关闭 `T1` 对比（`V21 BLUR_ON → V22 Pass 1 / Pass 2`）：
    - `run1`：`1.78% / legacy 8.31% / 95th 9ms / 99th 17ms / Slow UI 9 / SF_MISSED 5` → Pass 1 **`0.33% / legacy 2.51% / 95th 5ms / 99th 10ms / Slow UI 1 / SF_MISSED 2`**；Pass 2 `0.56% / legacy 2.67% / 95th 7ms / 99th 11ms / Slow UI 1 / SF_MISSED 7`。
    - `run2`：`0.71% / legacy 3.25% / 95th 7ms / 99th 11ms / Slow UI 3 / SF_MISSED 3` → Pass 1 `0.71% / legacy 4.10% / 95th 8ms / 99th 11ms / Slow UI 5 / SF_MISSED 5`；Pass 2 **`0.00% (0/700) / legacy 1.29% / 95th 5ms / 99th 8ms / Slow UI 0 / SF_MISSED 5`**。
  - `3× 140ms` 高频打断压测 `T2`：`V21` `0.65% / legacy 3.76% / SF_MISSED 9` → `V22 Pass 1` `0.99% / legacy 4.58% / SF_MISSED 6`（全部为 `LAUNCHER_APP_CLOSE_TO_HOME`，`SPLASHSCREEN_EXIT_ANIM`/`TASKBAR_COLLAPSE` 超帧归零）。
  - 真实 `1.0x` 正常启动/关闭收敛对齐正常（`tx=773.0624, ty=120.6024, scaleX=0.0411, scaleY=0.0658`）；此前 `8.0x` 动画缩放下的 `centerX` 停滞属于 `SpringAnimation` 缩放失真。
  - 回归状态：`BOOT_SHA`/`VENDOR_SHA`/`SYSTEM_SHA`/`FW_RRO_SHA`/`SF_SHA`/`GUI_SHA` 一致、`SLOT=0/1`、`SVCS=304`、`libEGL_mesa.so`+`libzstd.so` 已加载、`JDSP=3`、`POLL=20`、`LS=1`、`PPS=N`、`VOL=1/15`、`ERRS=0`、无新增 tombstone（最新仍为 `tombstone_06 2026-12-21 14:56`）。注：`Pass 2` 未重跑 `power_v2_probe`（已在 `V21` 两次 `fails=0`，`V22` 未改 PowerHAL）；`BIND_MOUNTS=3` 对应 `/bootstrap-apex/*` erofs loop 挂载。
- **B 站 `HDR 真彩` / ST 2094-40 / JamesDSP / 历史 F2FS 发现（本次会话实测）**：
  - 发现历史 `W06–W09` 异常窗口留下的 `/data` F2FS `dnode` 空洞及 `corrupted_inode`（超级块 `fs errors: corrupted_inode`）：仅从 CRC 校验通过的 `/sdcard/Download/` 原包保留数据重装了 `tv.danmaku.bili`（`a9cc54d8...`）与 `com.bytedance.android.doubaoime`（`3dc20d0d...`）；`com.antutu.*` 与 `/data/user/0/tv.danmaku.bili/app_blog_v3`（`ino 105913 = 0x19db9`）保持原样未动。
  - B 站 `HDR 真彩`：`c2.v4l2.hevc.decoder`、`P010`、`raw.color={5,6,6}`（`BT2020_ITU_PQ`）、`mastering.max-luminance=1000 / min-luminance=0.005`、`plane[45] AB30`、`renderRate=144.00 Hz`；该片源本身不含 ST 2094-40 动态 SEI（`hdr10-plus-info` 为空/0）。系统侧 ST 2094-40 链已由 `surfaceflinger`（`c3f29627...`）+ `libgui.so`（`deaa951d...`）及 `live-1221-01a2965a-r6/sys-s03-s04/hdr10p_sf_s03_sf10.json`（`perf_30fps: caps=60 frames=60 avgFrameMs=37.81ms status=OK tombstones_unchanged=True`）核实。
  - JamesDSP 播放态：`Standby: no`、`Process time ave=1.13799ms / max=4.2899ms`、`underrun partial=0 empty=0`（无 `convBench` 飙核）；既有 `AHAL_StreamAlsaBase: refinePosition: failed to retrieve presentation position: -1` 仍约 `11 Hz` 刷屏，暂列后续音频抛光项。
- **仍待处理/明确阻塞项**：`#47`（投屏退出后通知栏下拉失效，缺真实镜像投屏三阶段复现与验收）；`#10C`（PPS 快充，维持 `enable=N`）；`Launcher3` 仍未创建活跃 ADPF `HintSession`；高频 `3×` 压测残留 `LAUNCHER_APP_CLOSE_TO_HOME` 超帧；瞬态任务栏拉起时 `~50px` 偏移（独立 Launcher3 行为）；历史 F2FS 受损项（`antutu` 两包及 `app_blog_v3`）。收据：`live-1221-01a2965a-w08/v22-nolaunchblur/v22-receipt.json`。

## 此前 · W11-DEVFREQ / V21-MESA2633-ADPF2 / S04-SHADE47 · 2026-12-22T10:08+08:00

- `boot_a` **W11-DEVFREQ**，`31674368 B`，`d0c482d6e8c4da89b9bd97ec3e44f2b38fc5b4ed7504bc4246329b696e45e952`，`live-1221-01a2965a-w08/boot-W11-DEVFREQ-d0c482d6.img`（`#5`，Build ID `bb4d1fbabd47f62a9c04bfd877e2a5ad49af79e1`，`.config` `9b1d2bcd...` 与 `Module.symvers` `a0bea1e2...` 与 `W10-FINAL` 逐字节一致，零诊断符号）。在 `W10-FINAL`（保留 `msm_mdss` 提前停扫描 + `dpu_kms` 清理修复）基础上仅改 `msm_gpu_devfreq.c`（`polling_ms=50→20`、`upthreshold=50→45`、`downdifferential=10→12`；`msm_devfreq_active()` 同步自动收紧至 `20ms`）。直接回退链：`W10-FINAL`（`4995f8c0...`）→ `W02`（`e3380fad...`）→ `W01`（`e10d2031...`）→ `K2`（`df6d1f83...`）。
- `vendor_a` **V21-MESA2633-ADPF2**，`111783936 B`，`0431f661392da9dcd856f5fd8c8c9b8521d775039d7ce56515fd5f324782ebf3`，`live-1221-01a2965a-w08/v21-final/vendor-V21-MESA2633-ADPF2-0431f661.img`（700 节点，0 unlabeled，基于 `V18` 增量演进 `V19-POWERV2 → V20-MESA2633 → V21-MESA2633-ADPF2`）：
  1. **原生 PowerHAL V7 + ADPF 升级**：`bin/hw/android.hardware.power-service.tb371fc`（`e19020a3...`，16 KiB 对齐，匹配 `vendor_v18/lib64/libc++.so` `std::__1` ABI）、`etc/powerhint.json`（`2d414abc...`）、`etc/init/power.tb371fc.rc`（`ff1a039f...`）。支持 6 种模式（`INTERACTIVE`/`LAUNCH`/`EXPENSIVE_RENDERING`/`SUSTAINED_PERFORMANCE`/`LOW_POWER`/`AUDIO_STREAMING_LOW_LATENCY`）、`CPU+GPU` 全量 `SessionHint`、按线程 `SYS_sched_setattr` `uclamp.min` PI 调节 + 独立 `ADPF_GPU`/`ADPF_GPU_HIGH`、`top-app/cpu.uclamp.latency_sensitive=1`、`capabilities SYS_NICE`、`group system readproc`（修复 `/proc` `hidepid=invisible,gid=3009` 拦截 `ADPF` 会话创建的真 bug）。
  2. **统一升级 `Mesa 26.3.3`**（消除原 `25.2.8` GLES 与 `26.3.0-devel` Vulkan 版本割裂）：`libgallium_dri.so`（`78701caa...`）、`libEGL_mesa.so`（`62e6fda7...`，`47/47` 导出一致，保留末尾追加 `RGBA_1010102`）、`libGLESv2_mesa.so`（`3f704545...`，`gl* 358/358` 零增删）、`vulkan.freedreno.so`（`9169a5f6...`，`HAS_HMI=True`，链接 `libzstd.so` 1.5.7，上游内置 `F_DUPFD_QUERY`）。诚实保持 `a6xx` Vulkan **`1.3.363` / `190` 扩展**（`storageBuffer8BitAccess=0`、`optimalBufferCopy*=128`，不虚报 1.4）。
  3. **保留 SF 管线 `12.89 / 8.50 ms`**：实测 `6.0/4.5ms` 导致 `SystemUI` janky 暴涨至 `48–51%`、`SF missed 201`；`10.0/8.5ms` 仍使 `SystemUI` 回升至 `2.30–2.87%`、`SF missed 43`，按实测保留最稳 `12.89/8.50`。
- `system_a` **S04-SHADE47**，`1329352704 B`，`79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd`（回读一致，未动）。
- **直接回退链（`vendor_a`）**：`V20`（`2c4862c8...`）→ `V19`（`d0c11e2b...`）→ `V18`（`8c7bf659...`）。
- **双轮严格实机验收（含 `10/10` 无人值守连续重启）**：
  - `10/10` 重启全过（`dt=[34.6, 41.5]s`、`up=[19.80, 25.80]s`，每轮 `poll=20 / ls=1 / sess=1 / svcs=304–306 / ctl_fail=0 / errs=0`，`w11-v21-10boot.json`）。
  - Pass 1 & Pass 2（第 10 次重启后独立复跑）：`power_v2_probe` 两次均 `fails=0`（`EXPENSIVE_RENDERING 587/305MHz`、`AUDIO_LOW_LAT 1075.2/300MHz`、`INTERACTION` 自动回落、`LOW_POWER` 抑制、`ADPF CPU+50% uclamp_min=311 + c4=1766.4/c7=1862.4MHz`、`ADPF GPU 9ms→587MHz`、`SUSTAINED_PERFORMANCE uclamp=512/gpu=490/c7=844.8`、`close()` 归零）；`SystemUI` 实机 `Active Sessions:` 活跃注册；无 bind-mount；3 核心进程 `maps` 证实真实加载 `Mesa 26.3.3` + `libzstd.so`；`EGL 60/15 RGB10A2`（`CHOOSE8=8888 / CHOOSE10=1010102`）；`144/120/60Hz` 切换与 `HDR [2,3,4]`（`420.0 / 0.323 nits`）正常；`#14` 负载可达 `3.187GHz` 后回落 `305MHz`；`JamesDSP`（`JDSP=3`）、`WoWLAN`（`disconnect` + `GTK rekeying failure`）、`PPS=N`、`vol=1/15`、`sde54` 512K 全零、`misc` 4K 全零、`b01.attempt` 保留；`MISMATCH=0 / POWER_ERRS=0 / GL_VK_ERRS=0 / SMMU_FAULTS=0 / DPU_VBLANK=0`，无新增 tombstone（`tombstone_06` 为调试初版探针空指针记录）。
  - 流畅度对照（`baseline_w10 → w11_v21_final_p2`）：`Launcher3` `0.77%/1.79% (p99=12ms) → 0.51%/1.02% (p99=9ms)`、`SystemUI` `2.34%/7.02% (p99=20ms, gpu_p99=13ms, slow_draw=4) → 1.14%/1.14% (p99=12ms, gpu_p99=6ms, slow_draw=0)`、`Settings` `cold=376→336–368ms`、`vsync_delta_p90=6.945–6.947ms`。
- **诚实未覆盖/待后续项**：本次未在 `V21` 上重播 B 站真实 `HDR10+` 在线视频（已核 Codec2 `1997cb01...`、`system_a` `79b9d64c...` 未变及 `HWC04 hdr10plus=true`）；`#12` 回弹打断与 `Launcher3` 偶发 `stale_fc_lt_sc`（`0–2` 帧）属于独立 framework/HWUI 问题；`#47` 真实镜像投屏三阶段手动复核与 `#10C`（`enable=N`）维持原状。收据：`live-1221-01a2965a-w08/w11-v21-receipt.json`。

## 此前 · W10-FINAL / V18 / S04-SHADE47 · 2026-12-22T09:24+08:00

- `boot_a` **W10-FINAL**，`31674368 B`，`4995f8c017aca93de8a30a7e6b76621f6ea130617ff8ddb6a7f69f79eeb60aae`，`live-1221-01a2965a-w08/boot-W10-FINAL-4995f8c0.img`（Build ID `9b1677860049b6d4560802d38b4691e317d6c540`，`hdr_v=2 cmd1_len=430 cmd2_len=0`，`.config` `9b1d2bcd...` 与 `Module.symvers` `a0bea1e2...` 一致，零诊断符号泄漏）。直接回退链：`W02`（`e3380fad...`）→ `W01`（`e10d2031...`）→ `K2`（`df6d1f83...`）。
- `vendor_a` **V18**，`111747072 B`，`8c7bf6592add61262bafcd8e474d4eff9d79f57bc932668ccb241331c3c8b3c3`（回读一致，未动）。
- `system_a` **S04-SHADE47**，`1329352704 B`，`79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd`（回读一致，未动）。
- **偶发启动 DRAM 坍塌（30–86× 吞吐暴跌 / 陈旧 DMA 页 / `ctl_0 -22` / `apexd`·`vold` 失败）彻底根治**：
  - **精确到单寄存器比特根因**：bootloader 遗留双 DSI `cont_splash`（`INTF_1/2 active=0x6`、`CTL_0 ctl_act=0x1`）持续扫描期间，`msm_mdss_enable()/disable()` 在子设备 probe 期间反复开关 `DISP_CC_MDSS_MDP_CBCR`（`0xaf0200c`: `0x80000220 → 0x221`）并重写 UBWC（`dpu_kms_halt_legacy_scanout()` 要到 3–9s 后才执行）。`W09-CORE-DIAG`（`w09corediag_r04.txt`）抓到 `pll0_en`/`rcg_post` 后仍为 `269/363us`，置位 `0xaf0200c` `BIT(0)` 瞬间崩至 `8800/9020us`（`t=1.948s` 再次置位又瞬间恢复）。
  - **原生最小修复**（`live-1221-01a2965a-w08/hang-diag/w10final-build/msm-mdss-w10-halt-fw-scanout.patch` + 保留 `w07-build/dpu-kms-w07-clean.patch`）：在首次 `msm_mdss_enable()` 的 `clk_bulk_prepare_enable()` 成功后、写 UBWC 及任何 `disable()` 前，通过 DT 子节点 `qcom,sm8250-dpu` 的 reg 资源一次性停掉残留扫描输出（`active=0x6 still=0x0 ctl_act=0x1 wait=3028us ctl_tries=0 ctl_fail=0x0`），随后 `msm_dpu` 看到 `active=0x0, wait=0us, ctl_retries=0`。零硬编码物理地址、零 `kernel/reboot.c` 改动、保留原生 `schedutil` 调频。
  - **实测验收**：`W09-HALT-EARLY` **30/30** + `W10-FINAL` **30/30** = **连续 60/60 轮无值守 `ACK→ACK` 重启全过**（`W10-FINAL`: `dt=[34.6, 41.3]s`、`up=[17.40, 24.50]s`、0 失败、0 `fb`、0 `ctl_fail`、0 `ctl_retries`；相对原 ~22% 失败率 `p = 0.78^60 ≈ 3.4e-7`）。
  - **收尾与健康复核**：`sde54` 前 512 KiB 全零（`07854d2f...`）；`misc`（`sda3`）旧 `bootonce-bootloader` 已备份至 `misc-sda3-before.bin` 并清零（`e5a00aa9...`）；`b01.attempt` 完好保留；`schedutil`、音量 `1/15`、PPS `enable=N`、Wi-Fi 启用、WoWLAN（`disconnect` + `gtk_rekey_failure`）、144 Hz HDR `[2, 3, 4]`（`420.0 / 0.323 nits`）、JamesDSP（`Effect ID 19`）、303 项系统服务均正常。收据：`live-1221-01a2965a-w08/w10-final-receipt.json`。

## 此前 · W02 / V18 / S04-SHADE47 · 2026-12-21T20:56+08:00

- `boot_a` **W02**（`K2-W02`），`31670272 B`，`e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7`，`live-1221-01a2965a-w08/w02/boot-K2-W02-e3380fad.img`（`ath11k` Build ID `5a54d367c2c045d0d2c78e65689b7ee9c563f770`）。直接回退件：`W01`（`e10d2031...`）→ `K2`（`df6d1f83...`）。
- `vendor_a` **V18**（`V18-AUDFIX-HWC04-JDSP-CSD2`），`111747072 B`，`8c7bf6592add61262bafcd8e474d4eff9d79f57bc932668ccb241331c3c8b3c3`，`live-1221-01a2965a-w08/v18/vendor-V18-AUDFIX-HWC04-JDSP-CSD2-8c7bf659.img`（700 节点，0 unlabeled，基于 `V17` 仅改 `lib64/libv4l2_codec2_components.so` `1997cb01...`；`lib64/libv4l2_codec2_v4l2.so` `84ace2a5...`、`etc/audio_effects_config.xml` `1b2a7e7a...`、`bin/hw/android.hardware.composer.hwc3-service.drm` `12140423...`、`etc/wifi/wpa_supplicant_overlay.conf` `b0cfcf22...` 全部持久化校验通过）。直接回退链：**`V17`**（`e1128c673c9b20660645eb751cbf93ef28ea3b524eeb429629e107d4da0b454b`）→ `V16`（`35af78e136191ecb9ede1d367a07cc6d53b4516238a6fb1e6ea763aae2e02e35`）→ `V15`（`df539454e6e7a99bfaf1a6a3c7f51ceb677dbd5dcc5b2596ff5dd31ee5d1b222`）→ `V14`（`7517e6688d6f1633c6c361227c327904362759d5191a110d4474052cdae8132d`）→ `V13`（`7bcf8f08...`）→ `V12`（`aa429701...`）→ `V11`（`7d86cd25...`）。
- `system_a` **S04-SHADE47**，`1329352704 B`，`79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd`，`live-1221-01a2965a-w08/s04-shade47/system-S04-SHADE47-79b9d64c.img`（4415 节点，0 unlabeled，仅更新 `SystemUI.apk` `c26bfa7a953e7eb3c66b33cc98948c2fd93406a7589495afae39270566951a55`）。直接回退件：**`S03`**（`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`）。
- **实时整机状态（收尾）**：`bootTag eeb7263cf36d`，A 槽 active+successful，双份 GPT 对齐，`retries=6`，`17/17` 服务，双路 ADB（`<DEVICE_SERIAL>` + `<LAN_IP>:45813`），`WoWLAN`（`disconnect` + `GTK rekeying failure`），`tb371fc_smb1396_pps` `enable=N`，`b01.attempt` 原样保留，电量 `58% / 3918 mV / 19.0°C / Charging / Good`，零新 tombstone（最新仍为 `2026-12-20 06:26 tombstone_04`），无 SMMU/DPU/ath11k/BUG/Oops 报错，已清理本次临时文件并回桌面息屏（`Asleep`，音量 `1/15`）。
- **本次已实装并实测通过**：
  1. **V18（B 站 `2000 尼特起步` `HDR 真彩` 卡 `128x128 NV12` 彻底修复）**：在 `V17`（`CSD+IDR` 合并，退出 `C2WriteView` 作用域后再同步 `QBUF`）基础上修复 `vb2_dma_contig` 要求 `contig_size >= sizeimage` 的 `-EFAULT`（`fetchLinearBlock(mIntfImpl->getInputBufferSize(), ...)`，`8388608 B`，补丁 `live-1221-01a2965a-w08/v18-csd/v18-csd.patch`）。TWRP 刷入后 `30.3 s` 正常启动无黑屏；无 bind-mount 持久化实测 `2000 尼特起步` `HDR 真彩`：`P010 3840x2176`（可见 `3840x2160`）、`BT2020_ITU_PQ`、`raw.hdr-static-info.mastering.max-luminance = 1000`、`plane[45] AB30`、`RX_DELTA=21022156`，零 `VIDIOC_QBUF`/Codec2 错误；另短测普通 1080p SDR（`NV12 1920x1088`、`DEVICE` 合成、`AB24` 回落）无回归。收据：`live-1221-01a2965a-w08/ag-v18.receipt.json`。
  2. **JamesDSP 原生 AIDL 扬声器专属挂载（V16/V17 实装并在 V18 持久化复验）**：`audio_effects_config.xml`（`1b2a7e7a...`）将 `<devicePort>` 修正为 `EffectConfig.cpp` 实际解析的 `<device type="AUDIO_DEVICE_OUT_SPEAKER" address="CARD_0_DEV_0">`；`Effect ID 19`（`James Audio DSP arm64`，`Session -0002`，`Internal=y`，`Enabled=y`，`Suspended=n`，`flags: 00000004 postproc / volume mgmt: none`，`float 48 kHz`）。播放态 `Standby: no / ave=1.10 ms / std=0.69 ms / max=4.44 ms / 零欠载`（原 `DynamicsProcessing` 均值 `28.3 ms`）；`audio` HAL 与 `audioserver` 均无 `convBench` 线程（`0.0%` CPU）；音量 `1→2→1` 调节正常并恢复 `1/15`。
  3. **HWC04（V15 继承至 V18）**：全部 3 个模式（144/120/60 Hz）均上报 `supportedHdrTypes=[2, 3, 4]`、`420.0 / 0.323 nits`、`dv=false`、`wideColorGamut=false`。
  4. **#47（`S04-SHADE47`）**：TWRP 刷入后 `30 s` 正常启动无黑屏（脚本末尾仅主机侧 `adb.exe` daemon 瞬断 `tcp:5037`，随后已补跑全项 Android 核验并落盘 `ag-s04-shade47.receipt.json`）。内屏横/竖屏左中右共 6/6 下拉展开（`isOnScreen=true`）与收起（`isOnScreen=false`）全过，`SystemUI PID 1122` 全程无重启/无崩溃/无 ANR。**仍待机主接坞/真实镜像投屏开始→进行中→退出同次手动复核。**
- **剩余观察与人工项**：`#47` 真实镜像投屏三阶段手动复核；`#24` 机主主观音画验收及 DRM/Widevine 未测；`#08D` 拔线真长睡（>10–60 分钟）3 轮实测；偶发 TWRP `adb reboot` 无背光挂起（本次 `V17`/`V18`/`S04-SHADE47` 连续三次均未复现）；`AHAL_StreamAlsaBase: refinePosition` `-1` 日志刷屏（后续独立抛光项）；`#10C` 保持 `blocked` / `enable=N`。

## 此前 · W02 / V16（TWRP 已写待重启核验） / S03 · 2026-12-21T20:18+08:00

- `boot_a` **W02**（`K2-W02`），`31670272 B`，`e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7`，`live-1221-01a2965a-w08/w02/boot-K2-W02-e3380fad.img`（`ath11k` Build ID `5a54d367c2c045d0d2c78e65689b7ee9c563f770`）。直接回退件：`W01`（`e10d2031...`）→ `K2`（`df6d1f83...`）。
- `vendor_a` **V16**（`V16-AUDFIX-HWC04-JDSP`，**TWRP 已写入并完成精确回读，重启时遇偶发无背光挂起待机主手动冷启进 Android 核验**），`111751168 B`，`35af78e136191ecb9ede1d367a07cc6d53b4516238a6fb1e6ea763aae2e02e35`，`live-1221-01a2965a-w08/v16/vendor-V16-AUDFIX-HWC04-JDSP-35af78e1.img`（700 节点，0 unlabeled，仅改 `apex/com.android.hardware.audio.apex` 与 `etc/audio_effects_config.xml`；`avbtool verify_image` 与 `jarsigner -verify` 均通过，zip 结构/偏移/压缩率与 `V15` 完全一致；`libjamesdspaidl.so` `67e12138...` 改为 `Flags::Type::POST_PROC + Flags::Volume::NONE`、移除 `-DJAMESDSP_REFERENCE_IMPL` 消除后台 20s 满核 `convBench` 线程，仅在 `<deviceEffects><devicePort type="AUDIO_DEVICE_OUT_SPEAKER" address="CARD_0_DEV_0">` 挂载扬声器）。直接回退链：**`V15`**（`df539454e6e7a99bfaf1a6a3c7f51ceb677dbd5dcc5b2596ff5dd31ee5d1b222`）→ `V14`（`7517e6688d6f1633c6c361227c327904362759d5191a110d4474052cdae8132d`）→ `V13`（`7bcf8f08...`）→ `V12`（`aa429701...`）→ `V11`（`7d86cd25...`）。
- `system_a` **S03**（`MEDIA32-HDR10P2-SF10`），`1329352704 B`，`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`，保持未动。
- **V15（HWC04）已实测通过**：`121404233961459a7139239aba99aa4c61d58e9018dfb06b9123fb695dac9ad6`，全部 3 个显示模式（144/120/60 Hz）均上报 `supportedHdrTypes=[2, 3, 4]` 与 `hdrOutputType=SYSTEM`（`420.0 / 0.323 nits`，不虚报 DV/WCG）。B 站已解锁并可选 `HDR 真彩`；在 `【4KHDR】可能是效果最好的HDR视频` 实测打通 **`P010` `3840x2176`（可见 `3840x2160`）+ `BT2020_ITU_PQ` + 真实静态/动态 HDR 元数据（`max-luminance=4000 / max-cll=355 / hdr10-plus-info`）+ `plane[45] AB30` + 音频 `Standby: no / ave=0.317 ms / 零欠载`**（音量 `1/15`）。收据：`live-1221-01a2965a-w08/ag-v15.receipt.json`。
- **B 站 `2000 尼特起步` `HDR 真彩` 卡在 `128x128 NV12` 根因已 100% 定位并离线造好 `V17`**：
  - 根因（`kprobe` 原始 `HFI_MSG_EVENT_NOTIFY` + 自写 `repro_venus_flush.c` 探针双证实）：部分影片（如 `2000 尼特起步`）在首帧 DRC 前收到 `raw.color={5,6,6}` 触发 `flush()`（`hfi_session_flush(HFI_FLUSH_ALL)`），随后按 MediaCodec `flush()` 契约直接送 `IDR`（或与 `CSD` 0ms 分包送）；`venus.mbn` 在收到带 SEI 的 `CSD → flush → IDR` 时上报虚假 `ed1=0x1000001 (SUFFICIENT), 128x128, NV12, prof=1, lvl=256, bdepth=0, bcnt=18` 并永久卡死；而将 `CSD+IDR` 合并为单 `QBUF` 时 100% 正常上报 `3840x2176 P010 min_bufs=18`。
  - **V17 已打包待刷**（基于 `V16`，**未刷机**）：`live-1221-01a2965a-w08/v17/vendor-V17-AUDFIX-HWC04-JDSP-CSD-792037f1.img`（`111747072 B`，`792037f14eafb15256a3206c6d88ae53e7fb2a09ed2b9e1fb36c5fb7e73f338`，700 节点，0 unlabeled，仅改 `lib64/libv4l2_codec2_components.so` `b2cfac1b...` 与 `lib64/libv4l2_codec2_v4l2.so` `84ace2a5...`，16 KiB 对齐，`NEEDED=30` 一致）。在 `DecodeComponent` 首帧出图前缓存非加密 H.264/HEVC 的 `CSD`（<=64 KiB），`flush` 后或首帧不含 `SPS` 时用 `C2BlockPool::BASIC_LINEAR`（先退出 `C2WriteView` 作用域刷完 DMA 缓存再 `QBUF`）合并成单 `AU` 提交。补丁：`live-1221-01a2965a-w08/v17-csd/v17-csd.patch`。
- **#47（`S04-SHADE47`）已打包待刷（未刷机）**：`live-1221-01a2965a-w08/s04-shade47/system-S04-SHADE47-79b9d64c.img`（`1329352704 B`，`79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd`，4415 节点，0 unlabeled，仅换 `SystemUI.apk` `c26bfa7a...`）。脚本：`scratch/flash_s04_shade47.py`。
- **其他现场观察**：
  - `#08C` 意外捕获真实 `ath11k_pci` RDDM 固件崩溃（`t=867.766s`，fw `0x10121492`），驱动自动触发硬件重启并在 `1.26s` 内恢复关联 `<WIFI_SSID>` 与无线 ADB（端口 `36431 → 41227`）。
  - `AHAL_StreamAlsaBase: refinePosition: failed to retrieve presentation position: -1`（`StreamAlsaBase.cpp:92` `proxy_get_presentation_position` 返回 `-1`）播放期间约 11 Hz 刷屏，暂列后续音频抛光项。
  - `#10C` 维持 `blocked` 且 `tb371fc_smb1396_pps` `enable=N`；`b01.attempt` 保留不动。
- **机主醒来后恢复顺序**：长按强制重启进 Android（若进 TWRP 直接重启）→ 核验 `V16`（JamesDSP 扬声器专属挂载、`POST_PROC + Volume::NONE`、无 `convBench` 飙 CPU、音量 `1/15`）→ 刷入并实测 `V17`（重点复验 `2000 尼特起步` `HDR 真彩` 是否走上 `3840x2176 P010 AB30`）→ 刷入并验证 `S04-SHADE47`。

## 此前 · W02 / V14 / S03 · 2026-12-21T19:03+08:00

- `boot_a` **W02**（`K2-W02`），`31670272 B`，`e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7`，`live-1221-01a2965a-w08/w02/boot-K2-W02-e3380fad.img`（`ath11k` Build ID `5a54d367c2c045d0d2c78e65689b7ee9c563f770`）。直接回退件：`W01`（`e10d2031...`）→ `K2`（`df6d1f83...`）。
- `vendor_a` **V14**（`V14-AUDFIX-HWC03`），`111751168 B`，`7517e6688d6f1633c6c361227c327904362759d5191a110d4474052cdae8132d`，`live-1221-01a2965a-w08/v14/vendor-V14-AUDFIX-HWC03-7517e668.img`（700 节点，保留 `etc/wifi/wpa_supplicant_overlay.conf` `b0cfcf22...` 与 `libjamesdspaidl.so` / `libdynamicsprocessingaidl.so` 声明）。直接回退链：`V13`（`7bcf8f08620c9000d4ec8ae3cc2d7830bad5b65205a128d4bd8198370827be5f`）→ `V12`（`aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d`）→ `V11`（`7d86cd25...`）。
- `system_a` **S03**（`MEDIA32-HDR10P2-SF10`），`1329352704 B`，`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`，保持未动。
- **V13 音频卡顿根因与修复（实测通过）**：`V08` 在 `vendor/etc/audio_effects_config.xml` 中挂载 `<postprocess><stream type="music"><apply effect="dynamics_processing"/>`，`AudioOut_D`（4096 帧）灌入 `DPFrequency` 的 2048 采样环形缓冲导致 `SHCircularBuffer no space to write` 狂刷，占满 65.3% 单核（`DynamicsProces` 34.6% + `logd` 30.7%），`AudioOut_D` 均值耗时 `28.3 ms / max 49.4 ms`。V13 移除该 `<postprocess>` 段（保留 `jamesdsp` 与 `dynamics_processing` 声明），实测 `0 Effect Chains`、`DPFrequency=0`、`Process time ave=0.226 ms / max=0.828 ms`（活跃播放态）。注：`V13` 从 TWRP `adb reboot` 首次出现**背光不亮**无 USB 枚举，机主长按强制冷启进 TWRP（`SID0: KPDPWR_AND_RESIN`，`SID2/4: SOFT`，TWRP 无 `pstore`）后再重启 24.4s 正常；说明该偶发卡死发生在 `t=2.716s` `tb371fc-ktz8866.ko` 加载及 USB 枚举之前。收据：`live-1221-01a2965a-w08/ag-v13.receipt.json`。
- **V14 内屏 HDR 能力诚实上报（HWC03，实测通过）**：`drm_hwcomposer` 因内屏 DSI 无 EDID 将 `has_hdr_support_` 置为 `false` 导致 `GetHdrCapabilities()` 返回空，应用（B 站）降级为 1080p 8-bit SDR。`HWC03`（`7db9b0734015f16bc06a4c232b688245fa4b1d5610cec87b725b6bfb6ff5e4e3`，16 KiB 对齐、`NEEDED=17`、`UND=239` 与 `HWC02` 一致）仅在无 EDID 且支持 `AB30` 的内屏上返回 `{HDR10, HLG, HDR10_PLUS}` 与真实亮度 `420.0 / 0.323 nits`（保持 `has_hdr_support_=false` 以保留 `AB30 + ST 2094-40` 色调映射路径，外接 DP 仍走 EDID，不虚报 DV/WCG）。TWRP 重启 22.2s 正常（双路 `<LAN_IP>:34475`，retries=6，17/17 服务，零新 tombstone）；实测 `HWC Support: wideColorGamut=false hdr10plus=true hdr10=true hlg=true dv=false metadata=0` 与 `HdrCapabilities{mSupportedHdrTypes=[2, 3, 4], mMaxLuminance=420.0, mMaxAverageLuminance=420.0, mMinLuminance=0.323}`。注：因 `persistent_hdr=0`，`supportedModes[].supportedHdrTypes` 仍为 `[]`（视 B 站实测决定是否再开 `OutputType::kSystem`）。收据：`live-1221-01a2965a-w08/ag-v14.receipt.json`。
- **#10C 离线加固（保持 `enable=0`，未刷机）**：在 `0016`（`bfc602ad...`）基础上叠加 `0017-pps-remove-dead-i2c-fallback.patch`（`enable_lock -> chip->lock` 锁序、永久 I²C 失联锁存 `enable=false` + `dev_crit` + `SMB_HW_READY` 下回退 Fixed PD），11 项主机测试与 ACK `6.18.65` 真实 `modpost` 均通过（`live-1221-01a2965a-w08/pps10c/tb371fc_smb1396_pps.p17.ko`，`2c128ec8...`）。

## 此前 · W02 / V12 / S03 · 2026-12-21T18:21+08:00

- `boot_a` **W02**（`K2-W02`），`31670272 B`，`e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7`，`live-1221-01a2965a-w08/w02/boot-K2-W02-e3380fad.img`（`ath11k` Build ID `5a54d367c2c045d0d2c78e65689b7ee9c563f770`，`WR01_EXACT` + `REVERSED_AND_REPEATED`，6904 CRC / 106+15 模块 / DTB 仅加 `wakeup-source`）。直接回退件：`W01`（`e10d20310f07256bd2d9ddf6fe594c9600bdbaebc801e1437349f1ef3361c5db`，`31670272 B`）→ `K2`（`df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594`，`31666176 B`）。
- `vendor_a` **V12**（`V12-WOW`），`111751168 B`，`aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d`，`live-1221-01a2965a-w08/v12e/vendor-V12-WOW-aa429701.img`（在 V11 698 节点上仅增 `etc/wifi/wpa_supplicant_overlay.conf` `b0cfcf22...`，含 `wowlan_triggers=disconnect gtk_rekey_failure` 与 `wowlan_disconnect_on_deinit=1`）。直接回退件：`V11`（`7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a`，`111747072 B`）。
- `system_a` **S03**（`MEDIA32-HDR10P2-SF10`），`1329352704 B`，`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`，保持未动。
- **#08D 原生硬件唤醒（无胶水/无保活/无锁唤醒/无 5555）**：
  - 根因：① V11 缺 `/vendor/etc/wifi/wpa_supplicant_overlay.conf`，`s2idle` 默认关闭 WoWLAN 触发 `DEAUTH_LEAVING` 与固件重启，TLS 端口变化断连；② W01 默认全 MAC 规则被路由器 `<LAN_IP>` 单播 UDP `5050`/`987`/`5353`/ARP 及 Windows `adb.exe` 1s `Flags [.]` keepalive 反复秒醒（实测 `0.809s`）；③ 电脑端 `vivo pcsuite` 每次 USB 断开后约 0.78s 会向无线 ADB 端口发 `shell:settings get secure connbase_id`/`getprop`（解释了此前所有 `0.002–0.416s` 提前唤醒）。
  - 实装：**V12** 让 `wpa_supplicant` 开机及开关 Wi-Fi 后均自动启用 `disconnect + GTK rekeying failure`（实测 `NL80211_CMD_SET_REKEY_OFFLOAD` / `DRIVER_GTK_REKEY` 原生生效）；**W02** 以 4 条 IPv4/IPv6 `TCP PSH|ACK (0x18)` + `SYN (0x02)` 硬件 pattern 替代全 MAC 并恢复上游固件 NULL keepalive。
  - 实机核验：TWRP 写 V12 29.8s 正常启动；Fastboot 写 W02 30.6s 正常启动（**无黑屏**，`retries` 从 `5` 恢复为 `6`；注：`W01` 曾于 Fastboot 重启后黑屏一次、机主手动进 TWRP 重启恢复，`V09` 曾因 `@integer/` 自引用黑屏回退）。A 槽 active+successful、双份 GPT 对齐、三分区精确回读、17/17 服务、双路 ADB（`<DEVICE_SERIAL>` + `<LAN_IP>:35495`）、零新 tombstone、零 `ath11k`/SMMU/DPU/DSI/TCPM 报错、息屏、`vol=1`。
  - 纯默认 `W02+V12` 三组受控 `s2idle`（零手动 `iw`）：`quiet_25s` 忽略路由器噪声与 1s keepalive 睡满 `13.319s`（随后 Windows `adb.exe` 1s×10 keepalive 超时重连触发 `IRQ 193`）；`adb_wake_4s` 在 `t=4.047s` 原 TLS 唤醒并返回 `ok=True (0.594s)`；`syn_wake_8s` 在 `t=8.078s` 新 `TCP SYN` 唤醒并握手 `141 ms`。三组全程 `fw_delta=0`、`deauth_delta=0`、`assoc_delta=0`、`ath_err_delta=0`、`same_adbd=True`、`same_port=True`、`wakeup=enabled`。DNS（`www.baidu.com` 17.7 ms）与 `www.gstatic.com:443` TCP 连通（镜像无 `curl`）。
  - 待机主现场收口：拔线真长睡（>10–60 分钟，期间不连 USB、若不需即时连也可先 `adb disconnect` 后用 `adb connect` `SYN` 唤醒）3 轮实测与耗电复核；另存 `b01.attempt` 保留不动，新收据为 `live-1221-01a2965a-w08/ag-v01.receipt.json`、`ag-b02.receipt.json`。

## 此前 · #08D 实装待核 · 2026-12-21 17:08 北京时间

同机 bootloader Fastboot 报告 boot_a 写入 W01 成功，重启后超过 90 秒未枚举。**尚无 Android 启动或分区回读收据。** 现场先核 USB、槽位、同机身份和镜像。V12 未写。vendor_a 与 system_a 最后已核为 V11、S03。见 [Gemini 接手说明](live-1221-01a2965a-w08/GEMINI-HANDOFF.md)，运行 `.\NEXT.cmd show -Id 08D`。
- W01 目标 31670272 B，`e10d20310f07256bd2d9ddf6fe594c9600bdbaebc801e1437349f1ef3361c5db`。
- K2 已验回退件 31666176 B，`df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594`。单步回退按 `live-1221-01a2965a-w08/plan.md`。
- `live-1221-01a2965a-w08/device.log` 和 `b01.attempt` 为本次写入记录。原始基底备份 `before-08d.md`。待核期间，以下为写入前版本。

# TB371FC 最近实装 · K2 / S03 / V11

## 此前 · 2026-12-21T16:17:49+08:00 · V11，16:31 复核

- boot_a K2 AB30-DITHER-GC，31666176 B，`df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594`，`live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img`
- vendor_a V11 TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC，111747072 B，`7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC-7d86cd25.img`
- system_a S03 MEDIA32-HDR10P2-SF10，1329352704 B，`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`，`live-1221-01a2965a-r6/system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img`
- 上一步仅变更 vendor_a。V11 直接回退件为 V10 TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10，111738880 B，`7dc65a781aabb47ed5c95dec4158b120a18e9517787df59502f589c3e27a1e3e`，`live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-7dc65a78.img`。各步回退关系见 `live-1221-01a2965a-r6/install-01/close-v11/RESULT.md`。
- V09 首版黑屏后回退 V08。成功链为 V09B 默认 144 Hz → S03 虚拟屏 10 位 → V10 EGL 10 位 → V11 HEVC Main 硬编及释放重入。S04 因缺 host bindgen 未实装。
- 反重力已完成上述刷写。本次收尾未写分区。复核 A 槽 successful、双路 ADB、17 项服务、三分区精确回读、4 个 V11 变更文件。无权限客户端 HEVC 16/16、AVC 10/10，含 1080p 和 4K。证据见 `live-1221-01a2965a-r6/install-01/close-v11/` 及上级目录 v09b、s03、v10、v11 各步收据。
- 下方各条均为此前镜像及验收记录。新任务按最新基底和授权执行。

## 此前 · 2026-12-21T15:13:48+08:00 · s02
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC02-DC-AUD02-HDR10PB-JDSP01（V08），111742976 B，c5b196267e4dc54fbb8dc41bc15b1df584f9d18408b8f0e58de0e4b8022f6df2，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img
- system_a MEDIA32-HDR10P2，1329352704 B，ec6a9bbb9755619e3dc381c2dbf8bdbe5af7785f09b15775c4acd677510f2ec8，live-1221-01a2965a-r6/system-media32-hdr10p2/system-MEDIA32-HDR10P2-ec6a9bbb.img（EROFS -zlz4hc,12，UUID d392d8bb-6c67-58f7-b0b2-091ad46c5bc2，4415 条目、0 unlabeled，仅替换 system/bin/surfaceflinger 与 system/lib64/libgui.so）。
- 本步回退 system_a（MEDIA32-HDR10P），1329352704 B，2d2835b6e7ab115cfad0af357968c25f19329882db4e6828d4f622a3e264e37a，live-1221-01a2965a-r6/system-media32-hdr10p/system-MEDIA32-HDR10P-2d2835b6.img；完整原始回退 system_a（MEDIA32），1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf，E:\TB371FC-Recovered-20261217\system_a.img。
- A 槽 active、successful（retries 6），双路 ADB、三分区精确回读、17 项服务、双份 GPT 全过，bootTag=3e5caac42c5f。已叠加实装：
  1. **开源 HDR10+（SMPTE ST 2094-40）全链路原生支持**：`system/bin/surfaceflinger`（dfe12acf88773f4d8010ad9f2793f65144e30262d3e01c335da5a3b9f5c4a332，NEEDED 一致、1403==1403 未解析符号零新增、16 KiB 对齐，`st2094-40-system.patch`）+ **`system/lib64/libgui.so`**（deaa951d94dc07e2f95dc8ca34d1ea8812236df88259d647e0512f1f68f564b8，NEEDED 一致、619==619 未解析符号零新增、16 KiB 对齐，`libgui-wb-hdr-metadata.patch`，修复 Android 17 QPR2 `WB_MEDIA_MIGRATION` 下 `Surface::queueBufferImpl` 漏拷贝 `maybeSurfaceInput->hdrMetadata`/`surfaceDamage`/`pictureProfileHandle` 的上游缺陷）。
  2. 实机 `libtonemap_test` 4/4 通过（含动态曲线区分、非法版本/截断回退、SDR/HLG 无回归）。
  3. 实机 SurfaceFlinger `VirtualDisplay` + `Presentation` + `SurfaceView` + `ImageReader`（`req=43 RGBA_1010102` 与 `req=1 RGBA_8888`，注：`VirtualDisplay` 不支持 `RGBA_F16=22`）对比 `MEDIA32` 基线：`stripped` 与原版逐点 `0.000000` 一致（`meanR=0.3347`）；`sceneA_only` 为 `0.4206`、`sceneB_only` 为 `0.2615`（`A vs B mad=0.15906 / p95=0.2941 / max=0.298`，全程 `desc=0`）；`dynamic` 帧 0–3 精确等于 `A`、4–7 精确等于 `B`、8–11 精确回退 `stripped`（全部 `0.000000` 偏差）；60 帧稳态 `37.78 ms`（基线 `37.83 ms`，0 掉帧、无新增 tombstone、无 SkSL 报错）。
  4. `vendor_a` 保留 V08：`c2.v4l2.hevc.decoder` 宣称并实测透传/清零 `Main10HDR10Plus`（ST 2094-40）+ 原生 AIDL `libjamesdspaidl.so`（UUID `f27317f4-c984-4de6-9a90-545759495bf2`）+ `<postprocess><stream type="music">` `DynamicsProcessing`（`session 65` 静音流实测双效果 `float 48 kHz stereo` 生效）。诚实关闭存根 `SpatializerSw`（`mHasSpatializerEffect:false`）。
- 证据在 live-1221-01a2965a-r6/install-01/s02.receipt.json 及 live-1221-01a2965a-r6/sys-hdr10p/（`st2094-40-system.patch`、`libgui-wb-hdr-metadata.patch`、`hdr10p_sf_baseline_media32.json`、`hdr10p_sf_media32_hdr10p.json`、`hdr10p_sf_media32_hdr10p2.json`）。

## 此前 · 2026-12-21T15:01:40+08:00 · s01
- system_a MEDIA32-HDR10P，1329352704 B，2d2835b6e7ab115cfad0af357968c25f19329882db4e6828d4f622a3e264e37a，live-1221-01a2965a-r6/system-media32-hdr10p/system-MEDIA32-HDR10P-2d2835b6.img（仅替换 `system/bin/surfaceflinger` dfe12acf...；boot_a=AB30-DITHER-GC，vendor_a=V08）。回退 system_a MEDIA32（c1861cbf...）。因上游 `libgui.so` `Surface::queueBufferImpl` 漏拷贝 `hdrMetadata`，实测 A/B 差异为 `0.00000`，据此在 s02 补齐。证据：install-01/s01.receipt.json、sys-hdr10p/hdr10p_sf_media32_hdr10p.json。

## 此前 · 2026-12-21T14:39:42+08:00 · v08
- vendor_a TU03-HWC02-DC-AUD02-HDR10PB-JDSP01，111742976 B，c5b196267e4dc54fbb8dc41bc15b1df584f9d18408b8f0e58de0e4b8022f6df2，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01/vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-c5b19626.img（回退 v07 e39c8b71...）。在 `com.android.hardware.audio.apex` 内原生合入开源 `libjamesdspaidl.so`（e75c1dbc...，16 KiB 对齐），将 `dynamics_processing` 移至 `<postprocess><stream type="music">`，移除存根 `ro.audio.spatializer_enabled=true`。`EFFECT_COUNT=19`，`JAMESDSP_PROBE_PASS`，静音流 `session 65` 同时挂载 `DynamicsProcessing` 与 `James Audio DSP arm64`。证据：install-01/v08.receipt.json。

## 此前 · 2026-12-21T14:14:12+08:00 · v07
- vendor_a TU03-HWC02-DC-AUD02-HDR10PB，110551040 B，e39c8b713d2e6641d08a83c85d67adff8d808c52a314d4e174243b60e3dbdc64，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud02-hdr10pb/vendor-TU03-HWC02-DC-AUD02-HDR10PB-e39c8b71.img（回退 v06b 02375b0d...）。证据：install-01/v07.receipt.json。

## 此前 · 2026-12-21T14:08:46+08:00 · v06b
- vendor_a TU03-HWC02-DC-AUD01-HDR10PB，110551040 B，02375b0d006337306d619b635bc8eaeefa2018d462f97afa79050ef05cd0cc5d，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01-hdr10pb/vendor-TU03-HWC02-DC-AUD01-HDR10PB-02375b0d.img（回退 v06 ad7459e1...）。Codec2 `external/v4l2_codec2` 透传 ST 2094-40，`c2.v4l2.hevc.decoder` 宣称 `8192/16777216 (Main10HDR10Plus/Main 6.2)`。证据：install-01/v06b.receipt.json。

## 此前 · 2026-12-21T14:03:26+08:00 · v06
- vendor_a TU03-HWC02-DC-AUD01-HDR10P，110551040 B，ad7459e181d49fbc45277ac7f1a69cea48d1dc9a8f19084cfc5d1c4ea754f54b，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01-hdr10p/vendor-TU03-HWC02-DC-AUD01-HDR10P-ad7459e1.img（回退 v05 9a745932...）。证据：install-01/v06.receipt.json。

## 此前 · 2026-12-21T13:54:25+08:00 · v05
- vendor_a TU03-HWC02-DC-AUD01，110546944 B，9a745932e10045f8502bd69c27b4cb1e12229d28dcb5ef2f52c37472375a2209，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc-aud01/vendor-TU03-HWC02-DC-AUD01-9a745932.img（回退 v04 66f98e9e...）。证据：install-01/v05.receipt.json。

## 此前 · 2026-12-21T13:24:57+08:00 · v04
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC02-DC，110546944 B，66f98e9eeed3820c55431ddd7ad7735d6abf6f7ef9e1011caa68bef5e33139ec，live-1221-01a2965a-r6/vendor-tu03-hwc02-dc/vendor-TU03-HWC02-DC-66f98e9e.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29，live-1221-01a2965a-r6/vendor-tu03-hwc02/vendor-TU03-HWC02-3e74589f.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。已叠加实装：AB30（8/8 平面）+ 8-bpc pingpong 空间抖动 + DSPP GC（CRTC 93/94/95 暴露 GAMMA_LUT_SIZE=1024）+ HWC02（全屏与混合 kDefault 叠加层 HDR 保持 AB30）+ vendor/etc/displayconfig/display_id_0.xml（KTZ8866 0xdb 线性 0.323..420.0 nits，displayBrightnessNits=sdrWhitePointNits=256.020020）。v04-kms 17 组 scan7 与 10 组 stock7（26/26 回读）全过，零 DPU/DSI/SMMU 报错。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v04.receipt.json、v04-kms.json、finalscan-1797830712852457100.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T13:20:53+08:00 · v03
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC02，110546944 B，3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29，live-1221-01a2965a-r6/vendor-tu03-hwc02/vendor-TU03-HWC02-3e74589f.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。HWC02（35d59191）已实装，仅改 GenericCompositionPlanner.cpp（!UseColorPipeline() 时含 PQ/HLG 即全客户端展平保持 AB30，防止 kDefault 叠加层掉回 AB24）。scan7 17 组全过。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v03.receipt.json、finalscan-1797830471666547800.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T13:11:54+08:00 · k2
- boot_a AB30-DITHER-GC，31666176 B，df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594，live-1221-01a2965a-r6/ab30-dither-gc-pack/boot-ab30-dither-gc-01.img
- vendor_a TU03-HWC01，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 boot_a，31666176 B，c61dd73ffcc29d32205818baac9de9b9d6c7752a678e4b4863a668bd76efecfd，live-1221-01a2965a-r6/ab30-dither-pack/boot-ab30-dither-01.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。内核 80a69259 已实装（AB30 + 8-bpc pingpong 空间抖动 + DSPP GC 1024 项 GAMMA_LUT），106+15 模块、6903 个 CRC 校验通过。CRTC 93/94/95 均暴露 GAMMA_LUT=0 / GAMMA_LUT_SIZE=1024。k2-kms 12 组全过，lm/encoder 连续 4 帧 MISR CRC 稳定，前后 dmesg 无 DPU/DSI/SMMU 报错。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 k2.receipt.json、k2-kms.json、finalscan-1797829934227273800.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T13:09:48+08:00 · k1
- boot_a AB30-DITHER，31666176 B，c61dd73ffcc29d32205818baac9de9b9d6c7752a678e4b4863a668bd76efecfd，live-1221-01a2965a-r6/ab30-dither-pack/boot-ab30-dither-01.img
- vendor_a TU03-HWC01，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 boot_a，31666176 B，14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252，live-1221-01a2965a-r6/ab30-pack/boot-ab30-01.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。内核 5b77f90a 已实装（AB30 + 8-bpc pingpong 空间抖动），106+15 模块、6903 个 CRC 校验通过。k1-kms 12 组全过，lm/encoder 连续 4 帧 MISR CRC 稳定，前后 dmesg 无 DPU/DSI/SMMU 报错。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 k1.receipt.json、k1-kms.json、finalscan-1797829812175967400.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T12:59:16+08:00 · v02
- boot_a AB30，31666176 B，14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252，live-1221-01a2965a-r6/ab30-pack/boot-ab30-01.img
- vendor_a TU03-HWC01，110546944 B，2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519，live-1221-01a2965a-r6/vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba，live-1221-01a2965a-r6/vendor-tu03/vendor-TU03-67f179d5.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。HWC01（881e1a60）已实装。scan7 17 组中 PQ/HLG（43/44/45/47/48/32/33/35/36）全部切至 AB30，切回 SDR（40/46/34/37/30）全部回落 AB24。stock7 10 组冷启动 26 次回读全部不透明无倒序，01/02 全屏扫出 AB30，71/72/81 混合层仍为 AB24，系统输出仍为 SDR、无 GAMMA_LUT/抖动。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v02.receipt.json、v02-kms.json、finalscan-1797829173384934200.json、stock-AB30-TU03-HWC01-1797829227375985600.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T12:43:53+08:00 · b01
- boot_a AB30，31666176 B，14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252，live-1221-01a2965a-r6/ab30-pack/boot-ab30-01.img
- vendor_a TU03，110546944 B，67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba，live-1221-01a2965a-r6/vendor-tu03/vendor-TU03-67f179d5.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 boot_a，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7，live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。AB30 内核 27581bbe 已实装，13 组实测均列出 8 个支持 AB30 的平面。31 号 10 位 sRGB 图层扫出 AB30，PQ、HLG 视频仍为 AB24，13 组系统输出均为 SDR。HWC01 未实装。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 b01.receipt.json、b01-kms.json 及 device.log。历史记录中的当前状态不再适用。

## 此前 · 2026-12-21T12:40:55+08:00 · v01
- boot_a ROLE03B，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7，live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img
- vendor_a TU03，110546944 B，67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba，live-1221-01a2965a-r6/vendor-tu03/vendor-TU03-67f179d5.img
- system_a MEDIA32，保持原值，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。
- 本步回退 vendor_a，110546944 B，af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515，native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img。单变量、单分区，出现异常先核真实状态。
- A 槽 active、successful，双路 ADB、三分区精确回读、17 项服务通过。系统默认 Turnip 已实装。10 组视频 26 次回读均无透明像素，未加载测试驱动。
- 证据在 live-1221-01a2965a-r6/install-01/，本步为 v01.receipt.json、stock-ROLE03B-TU03-1797828106645573200.json 及 device.log。历史记录中的当前状态不再适用。

# 历史基底 · 2026-12-20

当时 vendor_a 为 PHOTO25，110546944 B，af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515。native35-01a291a2-r3\photo26\vendor-PHOTO25-af1fdf65.img。在 CAM26 上只改相机服务，保留权限与手电筒回调。机主实测首次对焦和后摄强制补光正常，成片清晰度另查。TWRP 和 Android 已核验、双路和 A 槽成功，详见 native35-01a291a2-r3\photo26\write.log、post-recheck.log、flash-plan.md。PHOTO25 验收时 boot_a 为 LED26、system_a 为 MEDIA32。当前状态见文件开头。

PHOTO25 回退件 vendor_a 为 CAM26，110542848 B，95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76。native35-01a291a2-r3\cam26\vendor-CAM26-95b8b7ed.img。仅更新相机服务、ueventd 对实际亮度节点的归属和 sysfs_leds 标签。TWRP 与 Android 精确回读、A 槽成功、双路、服务、后摄有灯前摄无灯、默认关闭、UID 1047 可写和 shell 不可写均验证。保留 UG35 的 USB 与 fstab，boot_a 仍为 LED26，system_a 保持 MEDIA32。证据与回退见 native35-01a291a2-r3\cam26\write.log 和 flash-plan.md。

CAM26 回退件 vendor_a 为 UG35，110538752 B，ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5。build-01a291a2-r2\images\vendor-ug35.img。保留 FS48 的 fstab，仅更新 USB Gadget 服务、rc 与对应策略。双份 GPT、TWRP 与 Android 均已核验。证据见 build-01a291a2-r2\35-write.log。UG35 与 NET35 合用，RNDIS 和 RNDIS+ADB 已通过实机 USB 网卡绑定 DNS 与 HTTPS。下列 FS48 是 vendor 回退件。system_a 保持 MEDIA32。

当时实装 boot_a 为 ROLE03B，31666176 B，a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7。live-01a293b9-r4\role03b\ROLE03B-a9b5dd84.img。仅替换 ROLE03 中的 tcpm.ko，Build ID 480161bf5934e429c36a32caeffb575abcfb5a4a。受电切主机后在发起伙伴发现前核实际 USB 角色，避免与 DWC3 复位交错。内核、DTB、充电、QMP01 及其余模块保持原样，vendor_a PHOTO25、system_a MEDIA32 锁定。已核原机 A 槽 successful、三个分区按精确字节回读、USB 与已配对 TLS、17 项服务及双向各 128 MiB 数据校验。直连速率 High-Speed。2026-12-21 #03 同次启动两轮已验：供电坞正反两面均枚举 480 和 10000 Mbps 下游 Hub，DP 配置成功；先断电再拔坞，正反向回原电脑线均自动回连，adbd 713 未重启，EP0 双向正常，各轮双向 16 MiB 校验通过。见 live-verify.log。此项仅验回连，不证明直连 USB 3.x 或外屏实显。证据见 live-01a293b9-r4\role03b\flash-plan-b.md、write.log、boot-verify.log、stream-check.json 和 post-stable.log。

ROLE03B 回退件 boot_a 为 ROLE03，31670272 B，97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40。live-01a293b9-r4\role03\ROLE03-97b50ce6.img。在 LED26 上只替换 tcpm.ko，Build ID 004854c2a0a82308ffac9bbb236a74aaca1c14fe。保留 PHOTO25 与 MEDIA32。首次 Fastboot 重启未见 ADB，机主反馈黑屏后按组合键进入 TWRP。TWRP 与 Android 回读三分区一致，正常重启后 A 槽 successful，双路与 17 项服务已核。首次黑屏原因未定。已有供电坞实测，机主确认不再反复响，但 QMP 进入 DP 时超时，断坞后 EP0out 未启用，有线未自动回连，常规重启恢复。见 live-01a293b9-r4\role03\flash-plan.md、recheck.log、android-after.log。

ROLE03 回退件 boot_a 为 LED26，31666176 B，3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a。native35-01a291a2-r3\torch26\LED26-3b015743.img。仅修正 BC12 设备树的闪光灯归属，内核、ramdisk、所有模块与充电策略不变。@4 错误子节点、重复探测及 overlay 警告已消失，@5 识别 18/04，默认关闭，上限 50mA。已验 A 槽成功、三分区回读、双路。见 native35-01a291a2-r3\torch26\write.log、flash-plan.md。CAM26 已处理该节点权限及手电筒状态通知。

LED26 回退件 boot_a 为 BC12，31666176 B，0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6。native35-01a291a2-r3\BC12-0fc4c1ba.img。在 NET35 上仅更新 ACK Image.gz、tcpm.ko、qcom_pmic_tcpm.ko。保留 07 高电平 DTB、UG35、MEDIA32 和其余 104 个启动模块。已验 A 槽成功、三分区实际长度回读、双路、两个新模块 ID、画面正常、电脑冷启动识别 SDP 与 vivo USB-A 自动识别 DCP。证据见 native35-01a291a2-r3\attach-write.log 和 attach\manifest.json。不可用旧 10B、07 或 NET35 直接叠加新项目。回退前按现场状态复核本次 attach\flash-plan.md。

本次已验回退 boot_a 为 NET35，31662080 B，61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce。native35-01a291a2-r3\NET35-61f23819.img。仅更新 07 内的 ACK 内核，保留 DTB、ramdisk、全部 106 个启动模块和 UG35。实机 07 中断仍为 level。A 槽启动成功、三分区逐长度回读一致。证据见 native35-01a291a2-r3\net-write.log。

上一已验回退 boot_a 为 07-level，31657984 B，5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0。build-01a291a2-r2\images\07-level-boot.img。在 10A 上只将内嵌 DTB 的 SPMI 父中断 PDC 1 恢复为原生高电平触发，内核和 ramdisk 不变。已回读、双路和 A 槽 successful。证据见 build-01a291a2-r2\07-write.log。后续基底保留高电平修复。旧 10B-boot.img 仍为边沿触发。

上一步 boot_a 10A，31657984 B，07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da。build-01a291a2-r2\images\10A-boot.img。原内核与 DTB 不变，仅换 qcom_pmic_tcpm.ko。Android 与 A 槽成功、启动模块 ID、三分区精确回读和 USB 电脑口通过，详见 build-01a291a2-r2\10A-实测.md。下列 QMP01 仍是原始回退基底。

仅供查证。实机当前状态需重新确认。以下 SHA-256 均按精确字节长度计算。

- boot_a QMP01，31657984 B，3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6。E:\TB371FC-Recovered-20261217\boot-qmp01-31657984.img
- vendor_a FS48，110534656 B，ab5ab0c527552939f5d7fb468c6e30685f53ce3672b3dd4caaf03832c1526066。handoff-20261219\fs48\vendor-fs48.img
- system_a MEDIA32，1330266112 B，c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf。E:\TB371FC-Recovered-20261217\system_a.img。作为 MEDIA32 回读基准。
- FS48 成果见 handoff-20261219\fs48\evidence\long-verify.txt。旧 RECOVERY.md 中写入步骤是历史记录，本次不重放。用户备份仅在台式机本机，不得上传或迁往共享目录。

开发时单变量、单分区。同机身份、物理直连、A 槽 active 和 successful、retry 至少 4、解锁、正常温度供电、至少 10% 和 3650mV，均须刷前实时核对。明示基底、新包、回退件的 SHA-256、大小、差异和可执行回退命令。本轮 #23 的 boot_a、vendor_a 由现场领取者核验后直接刷写和复测。boot_a 仅 bootloader Fastboot，is-userspace=no，容量 100663296 B，空打包和解包回核。vendor_a 仅同机 TWRP，在 tmpfs 按 32 MiB 分块续传，整包核对后写入，精确字节回读一致。上限 580661248 B，0 unlabeled。

复跑适用的完整门禁，核最终配置、DTB、固件、加载次序、模块 CRC 与 Build ID、ELF 依赖、16 KiB 对齐、VINTF、rc、权限与标签。4 KiB 仅限已核准的 26 个具体专有件和对应哈希。异常时保留 90 秒现场，先查实际回读再决定恢复动作。完成后确认启动成功、双路、各 HAL 和目标应用实际使用，保留失败日志和恢复证据。以本次实装计划和当前授权为准。
