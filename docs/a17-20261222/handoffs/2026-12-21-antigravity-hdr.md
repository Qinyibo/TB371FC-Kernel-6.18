# TB371FC · 交给 Gemini Antigravity

**初心第一。** 做干净、稳定、流畅、长期可维护、易移植、社区可复现的原生 Android 17 QPR2 / ACK 6.18.65。原生化，不加胶水层，不糊屎山代码。

**实测首错，直接改负责的原生组件。** 先看 AOSP、ACK、Mesa 现有实现，能复用就复用，能删就删。只处理真实失败和接口契约。删掉猜测性兜底、重复检查、包名特判、固定延迟和旁路。错误原样上报，资源由持有者释放。硬件能力看实测。

**单变量，增量编译，核验后立即刷机验收。** 机主已全权交办本轮 #23 的 boot_a、vendor_a 实装、复测和对应回退。由现场接手人执行，无需逐步询问。保留已验修复和用户数据。短报结果和阻塞，遇阻继续推进 HDR 链路上的独立工作。

在原台式机进入 `E:\TB371FC-Repair-1219`，读 `MASTER.md`，运行 `.\NEXT.cmd show`，读 `BASELINE.md` 和同目录下的 `live-1221-fc-r5\ANTIGRAVITY-INDEX.md`。按当前队列领取 #23。避开故障 D 盘，保留 out，无需翻旧聊天。

**从 V02 接手。** TU03 已修复 P010 采样，AB30 内核已装且能扫出 10 位 sRGB 图层。PQ、HLG 视频仍落在 AB24，内屏仍为 SDR。保持 AB30，只验证 TU03-HWC01。追到真实 HDR、色阶和退回 SDR 都有证据。#47 需要机主亲自点投屏授权，留到机主方便时再验。

---

# 内屏 HDR 实机断点 · 2026-12-21 12:46 北京时间

**下一步只换合成器。** 现在 10 位视频能解、能采样，内屏也能接收 10 位 RGB 图层。PQ 和 HLG 视频在合成后仍变成 8 位 SDR。先查合成器与 SurfaceFlinger 如何协商输出缓冲。

项目根 `E:\TB371FC-Repair-1219`。下文 `R` 指 `live-1221-01a2965a-r6`，`I` 指 `R\install-01`。本机工具目录如下。

```powershell
$W = '<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work'
Set-Location -LiteralPath 'E:\TB371FC-Repair-1219'
.\NEXT.cmd show
```

## 接手和实装

1. 核对原台式机、占用和队列。#23 为 ready 且现场空闲时，在同一 PowerShell 窗口执行下列领取与基线核验。若会话切换，用已领取的唯一 Owner。工具读取 `TB371FC_OWNER` 并与队列比对。

```powershell
$env:TB371FC_OWNER = 'AG-' + [guid]::NewGuid().ToString('N')
.\NEXT.cmd claim -Id 23 -Owner $env:TB371FC_OWNER
Set-Location -LiteralPath $W
python.exe -B -u .\site7.py AB30 TU03
```

2. 读 `I\plan.md` 的 V02 与回退段，按 `BASELINE.md` 在现场核验。前后用 `NEXT.cmd note` 记目标、结果与证据。保持 boot_a AB30，vendor_a 从 TU03 升到 TU03-HWC01，差异仅为 `/vendor/bin/hw/android.hardware.composer.hwc3-service.drm`。V02 回退到 TU03。使用有线同机 TWRP，按计划分开执行进入和写入。V01 曾在请求 recovery 后停在 bootloader，现场经过 90 秒观察并核对同机、A 槽和 `is-userspace=no`，再用 Fastboot 的 `reboot recovery` 进入 TWRP。先确认当前状态，出现 `.attempt` 先查回读和收据。
3. Android 回来后核 A 槽 successful、USB + 已配对 TLS 同机同次启动、3 个镜像精确回读、17 项服务、HWC 文件和实际 KMS 输出。平板直连、无播放、无密码锁屏条件下，运行已授权的离线静音探针，恢复原状。以下为 V02 成功启动后的复测，已有同名记录时换新 run ID。

```powershell
python.exe -B -u .\scan7.py AB30 TU03-HWC01 v02-kms 40 43 44 45 40 47 48 46 30 31 32 33 34 35 36 37 30
python.exe -B -u .\stock7.py AB30 TU03-HWC01 03 00 01 02 73 70 71 72 83 81
```

4. 看 `v02-kms.json` 的 `kms` 和 `output`。全客户端合成的 PQ/HLG 预期 AB24 → AB30 → AB24，普通 SDR 和混合图层复核透明度、色带、黑屏与残留。`RESULT` 表示采样完成，仍要核实际格式。若仍是 AB24，在同一帧对照 `GetTransferFunction()`、每层 CLIENT / DEVICE、`ValidateStagedComposition()`、AIDL 的 `clientTargetProperty`、SF 实际分配和 DRM 提交。混合层只剩 2 位 alpha，先查分层和遮挡。改动留在原生组件内。
5. 把实际收据、KMS 结果和回退件写到 `BASELINE.md` 与 NEXT。HWC01 请求的是映射后的 10 位 sRGB。真 HDR 另验面板链路、真实亮度和色域标定、PQ/HLG 显示模式、灰阶高光、左右一致、144 Hz、恢复和 SDR 切回。硬解成功、缓冲位深或属性开关都不能单独结案。

## 已实装与现场证据

| 环节 | 实测结果 | 证据 |
|---|---|---|
| V01 · TU03 | 系统默认 Turnip，10 个冷启动，26 次回读每次 8192 个像素全部不透明、亮度无倒序，覆盖 P010 与 8 位对照 | `I\stock-ROLE03B-TU03-1797828106645573200.json` |
| B01 · AB30 | 8 个平面都列 AB30。31 号 sRGB 测试里 2944×1840 主层 AB30，另有 AB24 层。13 次 KMS 模式均为 144 Hz | `I\b01-kms.json` |
| PQ / HLG | 43、44、45 号硬解到 RGBA_1010102 回读各 64 级，无倒序。物理扫描均为 AB24，13 次系统输出均报 SDR | `I\finalscan-1797828350333971200.json` |
| 开机和清理 | A 槽 successful，双路、17 项服务通过。测试包已卸载，息屏，媒体音量 1，无播放 | `I\device.log`、`I\v01.receipt.json`、`I\b01.receipt.json` |

`R\release\TB371FC-HDR-TU03.zip` 和 `R\display-verified.json` 是实装前快照。镜像版本以 `BASELINE.md`、收据和现场为准。原始回读先前显示 DSI Maximum 8，系统无有效亮度曲线。B01 中 KMS 色彩管线能力查询返回 errno 95，SF 仍报告 HDR 类型为空，亮度为 -1。尚无面板原生 10 位直出的证据。

## 后续与构建定位

- HWC01 已编译，ABI 对照和 13 个分支场景通过，尚未实装。补丁为 `R\hwc-original.patch` 与 `R\target.patch`，控制版匹配原服务。`W\inside-hwc.sh` 是 HWC 增量入口模板，`runbuild.sh` 实际调用 `inside.sh`，先核模块。TU03 的补丁顺序见 `R\patches\soong`、`R\patches\mesa`。
- 抖动和 DSPP Gamma 各有独立 boot，均从 ROLE03B 生成。顺序覆盖会丢 AB30。先在 AB30 基底单加 8 bpc 抖动，再在通过版上合入 GC 的两个依赖补丁。核 106 + 15 模块、6903 个符号 CRC、DTB、ramdisk、TCPM，分别验双路刷新、灰阶、禁用残留和恢复。参考 `W\ack\abgraph.sh`、`R\gc` 和 `native-stage1\patches\0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch`。
- `R\sf.patch` 处理 GPU 虚拟显示请求格式 43 却拿到 1 的问题。实机测试程序两轮各 598 项通过，系统服务仍为原版。此项与内屏合成分开。
- WSL `TB371FC-Rescue-1219` 交接检查时已停止。AOSP 树 `/var/tmp/role47-01a293b9/ubuntu/work`，同级工程锁 `/var/tmp/role47-01a293b9/.build-lock` 与 `graph.lock`。ACK 根 `/root/ack-net.A9YKhA/build`，锁 `.compile-lock`。同图单作业，Ninja -j4，ACK -j12。隔离树只构建目标模块。
- #47 等机主亲点真实镜像投屏授权，再采授权前、弹窗、镜像中、退出后的同次证据。07 的离线 APK 记录已在 `live-1221-fc-r5\shade47\apk-travel.json`。其他卡见 `I\OPEN-ITEMS.md`。

---

# V02 单独实装 HWC01

机主已交办 #23 实装。V01、B01 已完成。当前基底为 AB30、TU03、MEDIA32。保持 A 槽和用户数据，单次实装一个目标分区。接手时以 BASELINE.md 和现场精确回读为准。

| 角色 | 文件 | 字节 | SHA-256 |
|---|---|---:|---|
| 当前 boot_a | boot-ab30-01.img | 31666176 | `14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252` |
| 当前 vendor_a / V02 回退 | vendor-TU03-67f179d5.img | 110546944 | `67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba` |
| V02 新 vendor_a | vendor-TU03-HWC01-2098e83b.img | 110546944 | `2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519` |
| system_a 核对 | system_a.img | 1330266112 | `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf` |
| B01 回退 | ROLE03B-a9b5dd84.img | 31666176 | `a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7` |
| V01 回退 | vendor-PHOTO25-af1fdf65.img | 110546944 | `af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515` |

## V02 正向

在原台式机 `<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work` 中执行，当前窗口的 `TB371FC_OWNER` 应与 NEXT #23 实际领取者一致。核验 `site7.py AB30 TU03` 和 `BASELINE.md` 的条件后执行第一步。当前 HWC `93957620c834de35b5f8eba78b1e71acec5c4820e6ff0edbffcb8bbaaca587a7`，目标 `881e1a607f4d5876ac57d7b5b7074690e19aa0c45c0a53e100a20144180fd330`。两份 vendor 只差这个服务，696 项的其他内容及标签一致，见 `vendor-gates.log`。

第一步进入有线恢复模式，生成本次变更记录。

```powershell
python.exe -B -u .\install7.py enter v02 vendor AB30 TU03 TU03-HWC01
```

核对 READY TWRP。V01 曾在请求 recovery 后停在 bootloader。若复现，先保留 90 秒现场，用 see7.py 确认，按 install7.py 中的 fbgate() 核同机、A 槽与供电。若证实在正确的 bootloader，向已核实的串号执行一次 fastboot reboot recovery，再用 tw_find() 和 tw_state(t,"AB30","TU03") 核实 TWRP。

第二步在同机 TWRP 确认 vendor_a 已卸载、容量与基底一致，再执行单次写入。

```powershell
python.exe -B -u .\install7.py write-once v02 vendor AB30 TU03 TU03-HWC01
```

等到 VERIFIED 后复测。若连接中断或状态异常，保留 90 秒并核实分区内容与 .attempt、收据，凭实际状态决定恢复动作。

## 分步回退

选择与当前实装相符的一行。先执行 `enter`，核对目标模式和镜像后，另行执行 `write-once`。每个操作号只用一次。

| 实际状态 | 恢复后 | 操作参数 |
|---|---|---|
| AB30 + TU03-HWC01 | AB30 + TU03 | `undo-v02 vendor AB30 TU03-HWC01 TU03` |
| AB30 + TU03 | ROLE03B + TU03 | `undo-b01 boot AB30 TU03 ROLE03B` |
| ROLE03B + TU03 | ROLE03B + PHOTO25 | `undo-v01 vendor ROLE03B TU03 PHOTO25` |

V02 回退命令如下。两条分别执行，中间核对 TWRP。其他回退将动词后的参数整体换为表中对应行。

`python.exe -B -u .\install7.py enter undo-v02 vendor AB30 TU03-HWC01 TU03`

`python.exe -B -u .\install7.py write-once undo-v02 vendor AB30 TU03-HWC01 TU03`

若 Android 无法启动，按实际状态用同机有线恢复。V02 对应 `E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\vendor-tu03\vendor-TU03-67f179d5.img`，在 TWRP 核对映射、卸载、分块与整包 SHA、回读。B01 对应 `E:\TB371FC-Repair-1219\live-01a293b9-r4\role03b\ROLE03B-a9b5dd84.img`，在 bootloader Fastboot 核对 is-userspace=no、原机 A 槽、容量和供电。每步恢复后核验实际启动结果。
