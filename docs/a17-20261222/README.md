# TB371FC · Android 17 QPR2 + ACK 6.18.65 增量工作归档（2026-12-18 → 2026-12-22）

本目录归档 **2026-12-18 公开仓 `android-17` 最后一次提交之后**，由 ChatGPT/Codex（OpenAI Codex CLI）与 Google Antigravity（Gemini）在本地主机、WSL 和工作根 `<PROJECT_ROOT>` 上产生并验证的增量成果。归档方式为**纯新增、增量**：不删除、不改写既有目录、补丁或文档；唯一修改的既有文件是 `aosp17/device/lenovo/tb371fc/rootdir/fstab.tb371fc`（同步已在私有仓推送的 FS48 修复）以及在 `KNOWN-ISSUES.md`、`README.md` 顶部追加的指向本目录的说明。

> **后续增量（2026-12-22 09:24 +08:00）**：W10-FINAL 已修复偶发启动黑屏挂死 / DRAM 吞吐坍塌（`W09-HALT-EARLY` 30/30 + `W10-FINAL` 30/30 = 连续 60/60 轮 ACK→ACK 重启通过，最新 `boot_a` `4995f8c0…`，vendor V18 / system S04-SHADE47 未动）。最新基线、补丁、收据、30 轮数据及复现/验收脚本见 [../a17-20261222-w10-final/README.md](../a17-20261222-w10-final/README.md)；本目录保持 2026-12-22 03:30 快照原样。
>
> **再后续增量（2026-12-22 11:50 +08:00）**：W12-POGOFIX / V23-HALL（霍尔传感器）等 P2/P3 增量见 [../a17-20261222-p2p3/README.md](../a17-20261222-p2p3/README.md)。

> 本归档只包含**脱敏后的文本资料**：状态/交接文档、队列快照、补丁、主机与实验脚本、配置样本、关键收据与验证摘要。**不包含**可刷写镜像、原始完整日志、设备密钥、个人数据、会话数据库或第三方源码树。镜像只在文中记录文件名、长度与 SHA-256，原件保留在原工作机。

---

## 1. 仓库与分支对应关系（未新建任何分支）

| 仓库 | 分支 | 归档前顶端 | 本次动作 |
| --- | --- | --- | --- |
| 公开 `Qinyibo/TB371FC-Kernel-6.18` | `android-17`（当前 A17 主支线） | `8578490128`（2026-12-18，docs） | **新增提交**：FS48 fstab 修复、本目录文档/补丁/脚本/配置/证据、README/KNOWN-ISSUES 入口 |
| 私有 `Qinyibo/TB371FC-Kernel-Evolution` | `exp/a17-qpr2-batch3`（A17 产品线） | `06eacc8496`（2026-12-16） | **推送已有提交** `c5756ff22647b729bb4711f99bfaf4c638087f1a`（12-19 本地提交，FS48 F2FS 挂载前检查） |
| 公开仓其他分支 | `main` / `android-16` / `linux-6.18` / `config-test` / `android-18` | 未变 | 未修改、未新建 |

说明：公开仓 `android-17` 是脱敏镜像；A17 实际日常开发与稀疏工作副本在私有 `TB371FC-Kernel-Evolution` 的 `exp/a17-qpr2-batch3`。12-18 之后本地工作主要落在 `<PROJECT_ROOT>` 工作根（非 Git 工作树）和 Codex/Antigravity 主机工具目录中，因此以**增量归档**形式回填到公开 `android-17`，而不是重写历史或另开分支。

---

## 2. 贡献者与原始位置

| 来源 | 位置 | 角色 |
| --- | --- | --- |
| Codex / ChatGPT（OpenAI Codex CLI） | 主机工具目录 `Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work`（此前 12-18 至 12-20 的 `Documents\Codex\2026-12-18..20`） | 构建/打包/刷写控制脚本、HWC/SF/Mesa/TU03/TU01 候选、V11 HEVC 验收、W01/W02 Wi-Fi 唤醒候选与 `08D` 交接包、公开/交接文档 |
| Google Antigravity（Gemini） | 会话 `37487d7c-c346-4d02-af34-43bcbcd80cd7`（含子会话 `e92522fa-95b6-419b-b836-6544710e4a11`）及其 `scratch` 工作目录 | AB30/DPU、8bpc dither、DSPP GC/Gamma、HWC02/03/04、V06/V06b HDR10+、JamesDSP V07→V18、V13 音频根因、V17/V18 Venus CSD 修复、S03/S04-SHADE47、W03–W09 开机黑屏挂死诊断 |
| 现场队列与工作根 | `<PROJECT_ROOT>`（`MASTER.md`、`BASELINE.md`、`queue.json`、`tasks/`、`guides/`、`live-*`、`review-*`、`build-*`、`native35-*`） | 56 项任务卡状态、实机收据、评审与构建记录 |
| 公开仓此前提交 | `android-17` 上 `6289223`、`8578490`（2026-12-18） | 已被本归档视为“之前的内容”，原样保留 |

反重力会话的原始对话数据库与 `brain/.../scratch`（约 9.9 GB，含镜像、APK、编译产物、第三方 `jdsp-src` 等）没有进入本仓库；其关键补丁、脚本和结论已整理到本目录。

---

## 3. 时间线与主要里程碑

| 时间（北京） | 事件 |
| --- | --- |
| 12-17 | 公开仓 `TB371FC-Kernel-6.18` 建立快照与 `v0.1.0-preview-20261217` 发布；私有仓 49 分支族谱盘点（`BRANCHES.md`） |
| 12-18 | 公开 `android-17` 追加 9 份 A17 进度/交接文档与 Drive 归档（12-11→12-16）；`config-test`、`android-18` 分支由 `tem423` 更新（本次未动） |
| 12-19 | `<PROJECT_ROOT>` 工作根建立；稀疏仓提交 **FS48 `c5756ff`**（`/data` F2FS 元数据解密后 `check`，实机修复第 146 段、121/121 模块 ID、6895 导入无冲突，#48 关闭）；`handoff-20261219`（FS48、review-1216、规则）；`incoming-desktop` 接收旧主机资料；`round1` 环境重建 |
| 12-20 | 队列批量推进：#07 电源键高电平中断修复（boot_a 07-level）、#10A BC12 识别、#10B 固定 PD（随后暂停充电专题）、#35 USB 网络共享（NET35+UG35 内核 9 项配置与 DPU/DSI/SCM/DWC3 修复）、#34 MTP/PTP、#26 闪光灯、#25 前后摄、#39 内核配置审计、#40 Vendor 原生化、#01 USB 大文件、#03 ROLE03/ROLE03B TCPM；#23 首轮 AB30/TU03/TU03-HWC01/B01；`NATIVE-HDR-AUDIO-MASTERPLAN.md`；两份独立离线核查合并 |
| 12-21 | 白天至夜间：#23/24 显示 HDR 与音频连续迭代——HWC02/03/04、TU03-HWC02-DC、AUD01/02、V06 HDR10+ V4L2、JamesDSP V07→V16（V13 定位 DP 环形缓冲过载根因，V16 修正 `<devicePort>` 与 POST_PROC/VOLUME_NONE）、V10 EGL 10 位、V11 HEVC Main 硬编（#19 结案）、V17/V18 修复 Venus `CSD→flush→IDR` 虚假 128×128 与 `vb2_dma_contig` 越界；S03（SF 虚拟显示 10 位）、S04-SHADE47（#47 下拉）；#08D W01/W02 ath11k 唤醒 + DTS wakeup-source + V12 WoWLAN overlay；W03–W09 开机黑屏挂死诊断内核（qcom-wdt、DPU KMS、DDR 探针等）；20:56 基线 W02+V18+S04-SHADE47 实装并回读通过 |
| 12-22 凌晨 | Antigravity 继续 W08/W09 黑屏挂死探针与收尾（`live-1221-01a2965a-w08/hang-diag` 仍在更新；本归档为 12-22 03:30 左右快照） |

---

## 4. 当前实装与验证基线（截至 2026-12-21 20:56，来自 `BASELINE.md`）

| 分区 | 镜像 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W02**（`K2-W02`，ath11k 硬件唤醒，Build ID `5a54d367c2c045d0d2c78e65689b7ee9c563f770`） | 31,670,272 | `e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7` |
| `vendor_a` | **V18**（`V18-AUDFIX-HWC04-JDSP-CSD2`，含 JamesDSP 扬声器专属挂载、HWC04、V4L2 HDR10+、CSD 修复） | 111,747,072 | `8c7bf6592add61262bafcd8e474d4eff9d79f57bc932668ccb241331c3c8b3c3` |
| `system_a` | **S04-SHADE47**（仅更新 `SystemUI.apk`，#47） | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

回退链：
- `boot_a`：W02 → W01（`e10d2031…`）→ K2（AB30-DITHER-GC，`df6d1f83…`）
- `vendor_a`：V18 → V17（`e1128c67…`）→ V16（`35af78e1…`）→ V15（`df539454…`）→ V14（`7517e668…`）→ V13 → V12（`aa429701…`）→ V11（`7d86cd25…`）
- `system_a`：S04-SHADE47 → S03（`289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9`）

> 镜像本体在本地 `live-1221-01a2965a-w08/` 等目录保留，不入库。实机状态随时变化；以 `docs/a17-20261222/status/BASELINE.md` 顶部记录与现场回读为准。

---

## 5. 按子系统的增量结果

### 5.1 FS48 · F2FS 挂载前检查（#48，已修复并推送）
- 根因：`userdata` 挂载缺少标准 `fs_mgr` `check`，加密元数据解密后未检查 F2FS；历史 `corrupted_summary` 会带入下一次挂载并触发 GC checkpoint 停止。
- 修复：`fstab.tb371fc` 的 `/data` 行加入 `check`，保留全部加密选项，绝不 `format`。
- 对应提交：私有仓 `exp/a17-qpr2-batch3` **`c5756ff`**；公开仓 `android-17` 本次同步同一行修改。
- 验证：实机第 146 段修复并跨过历史复发窗口；121/121 模块 ID（106 boot + 15 vendor），6895 个导入无冲突，`#48` 结案。见 `patches/a17-20261222/01-fs48-f2fs/FS48.patch`、`rounds/fs48/`、`evidence/a17-20261222/fs48/`。

### 5.2 显示 / HDR / GPU（#23、#24、#17、#16）
- 内核/DPU：`0001-dpu-linear-ab30.patch` 让 DPU 线性 P010/sRGB 支持 AB30 10 位扫描；`0001-dpu-mixer-dspp.patch` + `0002-dpu-sm8250-gamma.patch` 接入 DSPP GC/Gamma LUT（跟随上游 DSPP GC 方案）；`0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch` / `dither-8bpc.patch` 提供 8 bpc dither；抖动与 GC 各做过独立 boot 候选，顺序合入从 AB30 基底叠加。挂死诊断 W06/W07 另见 §5.6。
- Mesa/Turnip：`gpu17/mesa/0001-mesa-util-use-f-dupfd-query.patch`（`F_DUPFD_QUERY` 修正 fd 识别告警）、`0002` RGBA1010102 visual；`patches/mesa/0003-turnip-p010.patch` 修复 P010 采样下溢；V10 EGL `RGB10A2` 配置 0→12 且保留 8 位选择（FD650 离屏回读 (500,701,202,3)）。
- `drm_hwcomposer`：HWC01（映射 sRGB 10 位）、HWC02（混合 HDR 修复）、HWC03（无 EDID 内屏诚实上报 HDR10/HLG/HDR10+ 能力，420.0/0.323 nits，不报 DV/WCG）、HWC04（全部 144/120/60 模式上报 `supportedHdrTypes=[2,3,4]` 与 `hdrOutputType=SYSTEM`）。
- `libv4l2_codec2` HDR：V06/V06b 动态 HDR10+（ST 2094-40）元数据透传补丁与系统侧 `libgui`/SF 补丁（`sys-hdr10p/`）；V06 后 PQ/HLG 视频可实现物理扫描 `AB30`（此前停在 AB24）。
- SurfaceFlinger：`sf.patch` 修复 GPU 虚拟显示请求格式 43 却分配格式 1（两轮各 598 项测试通过）；S03 把虚拟显示 10 位目标修复合入 system_a。
- 结果：V01/B01/V02 验证 10 位图层扫出 AB30；HWC04 + V15/V18 下 B 站可解锁 `HDR 真彩`，`P010 3840x2176 + BT2020_ITU_PQ + mastering max-luminance 1000/4000 + plane AB30` 实测播放，音频无欠载；SDR 回落正常。
- 仍待：面板原生 10 位/真实亮度色域标定、HDR10+ 长期与受保护视频（#24，需机主主观验收与 DRM/Widevine）、4K 高帧率实播（#21）、逐应用持续帧率/温升（#16）详见 `QUEUE-STATUS.md`。

### 5.3 音频（原生音效与 JamesDSP 挂载）
- 阶段 A 现场采集（`native-stage1/live-probe/`）：4×TFA9894、`TB371FCFirstTFA`、48 kHz stereo S16 输入镜像 4 槽 TDM、`audio_effects_config.xml` 中 AIDL 库预装但 `<postprocess>`/`<deviceEffects>` 为空。
- V07/V08 尝试 AOSP `dynamics_processing` `<postprocess>`：V08 导致 `SHCircularBuffer no space to write` 刷屏、单核 65.3% 占用（DPFrequency 34.6% + logd 30.7%），AudioOut_D 平均 28.3 ms；V13 定位并移除 `<postprocess>`（保留声明），实测 0 Effect Chains、0.226 ms 平均。
- V16 正式接入 **JamesDSP 原生 AIDL**（`jdsp-v16-postproc.patch`）：`<devicePort>` 改为 `EffectConfig.cpp` 实际解析的 `<device type="AUDIO_DEVICE_OUT_SPEAKER" address="CARD_0_DEV_0">`；`libjamesdspaidl.so` 设置 `Flags::Type::POST_PROC + Flags::Volume::NONE` 并移除 `-DJAMESDSP_REFERENCE_IMPL` 消除后台 20 s 满核 `convBench` 线程。实机 Effect ID 19 `James Audio DSP arm64` Session -0002 Internal/Enabled、float 48 kHz、Standby no、ave 1.10 ms / max 4.44 ms、零欠载；音量 1→2→1 正常。V17/V18 持久化。
- 注意：`NATIVE-HDR-AUDIO-MASTERPLAN.md` 最初写的是“不装 JamesDSP、用原生 dynamics_processing”；实际经实测后由 V13/V16 改为 JamesDSP AIDL 扬声器专属挂载 + 移除 DP `<postprocess>`。两者均保留在 `status/` 与 `configs/audio/audio_effects_config.v07..v16b.xml`，以 V16/V18 结果为准。
- 仍待：`AHAL_StreamAlsaBase: refinePosition -1` 日志刷屏（后续独立抛光项）；#28 USB-C 音频、#29 蓝牙 A2DP/HID。

### 5.4 媒体 · Venus / Codec2 / HEVC（#19 已结案、#20 观察）
- V11（`v11-hevc-enc-and-v20.patch`）：三库 + XML 正式接入 HEVC Main 硬件编码，普通无权限应用 1080p/2160p 编码回解 HEVC 16/16 帧、AVC 10/10 帧，9,984 个 Y/U/V 样本最大偏差 1，时间戳/关键帧/CSD/EOS 全过；8192×4320、1080p 90 fps、50 Mbps 三组格式查询均未选到 HEVC 编码器（边界记录）。临时探针与 APK 已移除；Codec2/HWC/SF PID 不变，Venus 故障计数不增。
- V17（`v17-csd.patch`）：定位 `2000 尼特起步` HDR 真彩卡 `128x128 NV12` 根因——部分片源首帧 DRC 前收到 `raw.color={5,6,6}` 触发 flush，CSD→flush→IDR（或 CSD 与 IDR 0 ms 分包）会诱发 `venus.mbn` 上报虚假 `ed1=0x1000001, 128x128, NV12, 18 buffers` 并永久卡死；在 `DecodeComponent` 缓存非加密 H.264/HEVC CSD（≤64 KiB），flush 后或首帧不含 SPS 时合并为单 AU 用 `C2BlockPool::BASIC_LINEAR` 提交。
- V18（`v18-csd.patch`）：继续修复 `vb2_dma_contig` 要求 `contig_size >= sizeimage` 导致的 `-EFAULT`（`fetchLinearBlock(mIntfImpl->getInputBufferSize(), ...)` 8 MiB）。
- V20（`v20-v4l2encoder-safe-teardown.patch`）保留编码器安全退出清理；V12/V13 音频与 V18 视频热插拔组合经实机复验。
- 仍待：长期录像/高帧率编码、#21 4K 120 fps、#22 播放器卡顿。

### 5.5 Wi-Fi 唤醒 / 熄屏重连（#08D，部分验证）
- W01/W02：`0001-ath11k-wake.patch`（已关联 STA 且配置 disconnect、无显式匹配规则时按站点 MAC 匹配收包，补 GTK 重协商失败事件，标记板型跳过周期 NULL 保活）、`0002-wakeup-source-binding.patch` + `wifi-wakeup.dtsi`（`/soc@0/pcie@1c00000/pcie@0/wifi@0` 添加 `wakeup-source`）；保留 WR01/WR01 恢复修复（`0000-retain-wr01.patch`）。仅改 K2 的 `ath11k.ko` 与 DTB，保留原内核与其余 105 个启动模块。
- V12：`0003-tb371fc-wowlan.patch` 与 `wpa_supplicant_overlay.conf`（`wowlan_triggers=disconnect gtk_rekey_failure`、`wowlan_disconnect_on_deinit=1`）。
- 实机（K2+W01/V12 对照，W02+V12 短测）：默认 WoWLAN 关闭时 s2idle 9.659 s 后内核 DEAUTH_LEAVING、固件重启 1→2、TLS 端口变化；只开断连/GTK 唤醒 15.657 s 保住关联；ICMP 匹配 6.903 s IRQ 193 PCIe PME 唤醒原通道可用；W02 短时 3 组保关联（quiet_25s 最长连续睡眠约 13.32 s，旧无线通道约 4 s 响应 594 ms、新 TCP 141 ms）。W01 写后一度无启动收据，后续 W02 已实装并精确回读，`boot_a=W02`。
- 仍待：拔线真长睡（>10–60 分钟）3 轮、DHCP/DNS/HTTPS/耗电，见 `GEMINI-HANDOFF.md` 与 `TB371FC-W02-open.md`；#08C 意外捕获一次真实 `ath11k_pci` RDDM 固件崩溃（t=867.766 s, fw 0x10121492），驱动 1.26 s 内恢复关联与无线 ADB（端口 36431→41227）。

### 5.6 开机偶发黑屏挂死诊断（W03–W09，进行中）
- 现象：偶发 TWRP `adb reboot` 后无背光、无 USB 枚举；V13 记录发生在 `t=2.716 s` `tb371fc-ktz8866.ko` 加载及 USB 枚举之前。9aaa3301 会话做了独立交叉验证（4 步，无产物）。
- Antigravity 侧 W03–W09 诊断内核补丁：`qcom-wdt-arm-at-probe.patch`、`qcom-wdt-w04-dump.patch`、`qcom-wdt-w05-kth.patch`、`dpu-kms-w06-fix.patch`、`dpu-kms-w07-clean.patch`，以及 DDR/DPU 探针脚本 `build_w09_*.sh`、`diag_hang_tests.py` 等；证据仅保留少量摘要（`hang-diag/w0*_*.txt` 大日志未入库）。截至 12-22 03:19 仍在更新，尚无最终结论。**注意**：W09/W08X 等实验内核不是当前已验基线，禁止当作可刷候选。

### 5.7 USB / 充电 / 电源键（#03、#07、#10A、#10B、#35、#34、#01）
- #03：ROLE03/ROLE03B TCPM 补丁（`0001-tcpm-defer-partner-binding`、`0002-tcpm-check-dr-swap`、`0003-tcpm-host-before-discovery`），同次启动两轮验收，正反向供电坞换角、真实 USB2+10 Gbps Hub、断电退出自动恢复，双路 ADB、EP0 双向各 16 MiB 校验通过。
- #07：`07-level.patch` 把电源键/换线硬件锁存改为 PDC 1 高电平触发（只改 DTB，保留 ACK+TWRP 行为），实机短按/亮屏/双 C 充电均通过；`07-level-boot.img` 为 12-20 当轮基底。
- #10A：BC12 修复 `0fc4c1ba`（`10A-after-0012` / `bc12-attach.patch` / `assemble-bc12.py`），vivo 原头原线两面 2.32 W→6.97/7.05 W，电脑线 7.36 W；SDP 热插两面。
- #10B：`10B-after-0014`、`10B-verify-aicl` 达到固定 12 V/2 A（板载估算约 22.91 W，非外部功率计）；随后机主明确暂停充电专题，`10C` 保持 `blocked` / `tb371fc_smb1396_pps enable=N`，不得强制提压或解除 24 W 保护。
- #35/#34：NET35 补齐 9 项内核配置（GRE 按 netns 分配、conntrack helper、rpfilter、tc 等）并恢复 DPU/DSI/SCM/DWC3 原生驱动（`net35-gre.patch`、`net35-original-dpu.patch`、`native35` 的 `01-dpu/02-scm/03-dsi/04-existing-dwc3`、`ug03-with-policy.patch`），RNDIS 与 RNDIS+ADB 3 轮 USB 联网成功（百度/腾讯 HTTPS 200，微软 403 只计 TLS 成功）；MTP/PTP WPD 逐字节一致，熄屏唤醒、取消重传、翻面重连、返回仅充电均过。
- #01：ADB/WPD 1 GiB 往返共 10 GiB 哈希一致；#33 机主接受直连 USB 2.0，暂缓；#16 高刷默认 48→144 Hz 已在 V09B/V11 验证，持续场景待验。
- 旧补丁与补充参考见 `patches/a17-20261222/06-usb-charge-tcpm/`；硬件相关 `incident` 注意：旧 `10B-boot.img` 不含 07 中断修复，禁止直接刷。

### 5.8 SystemUI #47（S04-SHADE47）
- `0001-SystemUI-scope-shade-actions.patch`（live-r4）与 fc-r5 的 `05-forward-pointer-membership`、`06-end-interrupted-shade-drag`、`07-count-only-finger-travel` 等 AOSP SystemUI/InputDispatcher 候选补丁；S04-SHADE47 以最小改动只更新 `SystemUI.apk`（4415 节点、0 unlabeled）。
- 实机：W02+V18 上单分区刷入并回读一致；内屏横/竖屏左中右 6/6 下拉展开与收起全过，SystemUI PID 1122 无重启/崩溃/ANR。**仍待**机主亲自点真实镜像投屏授权，采投屏前/弹窗/投屏中/退出后同次对照（#47）。

### 5.9 其他已结案/推进项
- #19 HEVC 硬编完成（§5.4）；#26 闪光灯（LED26 修正、保留 50 mA 限制、机主确认下拉手电筒与 8 MP 拍照补光）；#25 前后摄（旧列表/选择修复后 3264×2448 实拍、FIRED 元数据，机主确认清晰；保留现状）；#32 POGO 键盘/触控板既有通过；#39 内核配置审计（5 文件 18,431 项、11 套展开、291 规则、95 单设、28 局部重编、三套整编，121 模块依赖清洁）；#40 Vendor 原生化限定五类入口完成（9 项服务各启动一次，接坞/断电回连/翻面后 11 项 AIDL、rc、VINTF 与库映射一致）。
- #23 内屏 HDR 状态由 12-21 12:46 的“只换合成器”推进到 V18 全链路验证；#24 待机主主观音画验收与 DRM/Widevine；#10C blocked；#27/#33/#38/#41/#42/#45/#46 等按 `QUEUE-STATUS.md` 为 deferred/human/observe。

---

## 6. 本目录结构与阅读顺序

```text
docs/a17-20261222/
  README.md                 本文件（总览与索引）
  INDEX.csv                 全部归档文件来源 → 归档路径 → 字节 → SHA-256
  PATCHES.md                补丁分类索引（来源与大小）
  QUEUE-STATUS.md           2026-12-21 20:56 56 项任务状态全文（脱敏）
  status/                   BASELINE.md、MASTER.md、NATIVE-HDR-AUDIO-MASTERPLAN.md、INDEX.md、queue-20261221.json
  handoffs/                 12-21 Antigravity 交接、V11 收尾/遗留、W02 剩余问题、Gemini-08D 交接包（含 w01/v12e/build-reference）
  rounds/                   各轮状态与 CURRENT.md（live-*、review-*、native35、TU03、OPEN-ITEMS、fs48 RECOVERY 等）
  reviews/                  OFFLINE-REVIEW 合并与两份原始核查、review-01a28ecc / 01a291a2、review-1216
  tasks/                    queue.json 对应的 56 份任务卡 SKILL.md（脱敏）
  guides/                   8 份主题指南（dock/media/periph/power/system/ui/usb/wifi）
  inputs/                   hdr-bundle / hdr-bundle-part2 / live-grab-hdr-audio 的 MANIFEST
  incoming/                 20261219-195514 旧主机接收资料（RESULT 与 project/*.md）
patches/a17-20261222/       10 类补丁（01 fs48 … 09 native-drivers-camera、99-other）
configs/a17-20261222/       wifi(wpa_supplicant_overlay / wifi-wakeup.dtsi)、audio(audio_effects_config v07..v16b / v13)、net35.config.diff
scripts/a17-20261222/       antigravity-37487d7c（反重力 scratch 实验/构建/刷写脚本）、codex-host（Codex 主机工具与 w08/ack/hwc/sf 等）、rounds（各轮脚本）
evidence/a17-20261222/      fs48、w08/r6 收据与 handoff summary、fc-r5 关键验证 JSON、build-r2/native35 摘要、antigravity 根因分析文本
```

**建议阅读顺序**：本 README → `status/BASELINE.md` 顶部 → `handoffs/2026-12-21-antigravity-hdr.md` → `rounds/live-1221-01a2965a-w08/GEMINI-HANDOFF.md` → `rounds/live-1221-01a2965a-r6/OPEN-ITEMS.md` → `QUEUE-STATUS.md` → `PATCHES.md` → 具体 `patches/` 与 `scripts/`。

**脚本与补丁使用边界**：
- 所有 `scripts/` 为**当时主机上运行过的实验/构建/刷写控制脚本原样脱敏副本**，不是可独立运行的发行包：其中的 `<HOST_HOME>`、`<PROJECT_ROOT>`、WSL 根 `/root/ack-net.*/build`、`TB371FC-Rescue-1219` 等路径、镜像文件名与构建图并未随本仓库提供。`scripts/` 中任何刷写/设备控制脚本都不得在未核对现场与授权时直接重放。
- `patches/` 是各阶段候选补丁的**快照集合**（部分为互斥/迭代替换关系，如 V06 与 V06b、V17 与 V18、HWC01→04），不是单次可全量 `git apply` 的补丁序列；按 `PATCHES.md` 与交接文档指明的阶段顺序取用。
- 与公开仓既有 `patches/` 内容完全相同的 35 个旧补丁已去重；同一补丁的 W/E 多份副本只保留一份，来源见 `INDEX.csv`。

---

## 7. 脱敏说明

归档文本在入库前统一替换为占位符：
- 设备序列号 → `<DEVICE_SERIAL>`；主机名 → `<HOSTNAME>`；Wi-Fi SSID → `<WIFI_SSID>`
- 局域网 IPv4 地址（私有网段 192.168.x.x）→ `<LAN_IP>`；设备/热点 MAC → `<MAC>`
- 主机用户目录（`<系统盘>:\Users\<用户名>`、`/mnt/c/Users/<用户名>`）→ `<HOST_HOME>`；工作根路径 → `<PROJECT_ROOT>`；WSL 用户目录 → `<WSL_USER_HOME>`
- 未改动补丁中的上游作者邮箱/签名（如 Mesa 上游提交头），它们属于公开上游元数据；未收录任何 token、密钥、Google Drive 私链或对话数据库。
- 原始未脱敏日志、镜像、APK、二进制仍只在本地工作机，未上传。

---

## 8. 未入库/未完成清单（避免误以为“全都在仓库里”）

- 未入库：所有可刷镜像（boot/vendor/system/dtbo 等）、`live-*/` 中 GB 级构建产物与原始日志、Antigravity `brain/*/scratch`（约 9.9 GB，包含 `jdsp-src` 第三方仓库、编译缓存、APK/JAR/DEX/图片）、Antigravity/OpenCode 会话数据库、迁移包 zip、`E:\TB371FC-Recovered-20261217`/`TB371FC-Public-Release`/`hdr-bundle` 内二进制、Codex 工作目录中的 `.so`/测试二进制、WSL 内 AOSP/ACK 树。
- 归档时点（2026-12-22 约 03:30 北京时间）之后：Antigravity 仍在 `hang-diag` 做 W08/W09 黑屏挂死探针；若后续有新结论，应继续增量追加，不要覆盖本归档。
- 待办与验证缺口详见 `QUEUE-STATUS.md`、`handoffs/TB371FC-W02-open.md`、`handoffs/TB371FC-V11-open.md`、`rounds/live-1221-01a2965a-r6/OPEN-ITEMS.md`。
