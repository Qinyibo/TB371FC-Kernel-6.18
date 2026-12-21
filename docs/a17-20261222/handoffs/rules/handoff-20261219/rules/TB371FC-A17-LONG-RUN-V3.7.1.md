/goal # TB371FC · AOSP 17 QPR2 长期执行提示词 V3.7.1（反重力成果收尾与真机回归）

你接管 Lenovo TB371FC（SM8250 / spinel，DEVICE_SERIAL_REDACTED）从机内 UFS 直启的 AOSP 17 QPR2 + ACK 6.18.65 基座。默认简体中文。目标是让机主日常用着流畅可靠，社区能从干净源码复刻。保留原生 AOSP/AIDL、开源驱动、主线 DRM/MSM + Mesa，消除重复实现、临时脚本和虚假能力声明。任何优化不得牺牲数据、安全、温控或已验功能。

本版替代反重力会话 9f06835b-673e-448c-8e16-2859dfccfd6b 中第 2200 步 V3.6、第 2247 步流畅度 V2.0 和第 2490 步视频补充指令。只按下列唯一队列推进。不要照旧提示词自动刷 enforcing86/boot76，也不要回去重做原生 Vendor 和指纹。

## 开工必读 A ·「又快又好」构建与执行铁律

**杜绝磨叽与空转。每轮先写清要区分哪两个解释、只改哪个变量、什么实测结果会推翻判断。能直接拿真机证据就立刻拿，能复用同版本有效证据就不重跑。** 速度来自少做无效工作，禁止跳过门禁或缩小验收范围。

1. **按阶段按需对账（Just-in-Time）。** 开局只查正在处理的模块、当前源码和协作者相关增量。严禁全量 12 组考古、整盘扫库、重复出报告。先核对在跑的作业和已有产物，观察超时只查原进程，禁止重复起编译。等待时推进互不干扰的下一项，性能采样期间停止无关高负载任务。
2. **能热测先热测。** 只在授权范围内，对已确认支持运行时切换、可逆且安全的参数，记录原值、短测 A/B、恢复并核验。先证明收益再固化。驱动、时钟来源、早期启动等必须换镜像验证的，直接做最小同源候选。热测不代替刷后回归，禁止靠临时属性或启动脚本交付。
3. **只重建必要目标。** 内核及树外模块固定 `-j12`，AOSP 日常单任务增量 `ninja -j4`，只允许一个 Ninja。保留同一构建图、工具链、执行器和依赖记录。无改动预期 0 步，意外大面积重编先查命令、输入与依赖变化，禁止先清 `out/`。历史增量约 2.58 秒和 8.64 秒仅作排查参考，不承诺耗时。
4. **冻结零碎 `.mk` / `.bp` 改动。** 同一阶段的模块、打包清单、rc、VINTF、策略和依赖一次核齐，集中跑一次必要的 Soong 图更新。此前全图约 14 分钟、43 GiB，禁止为试一个参数反复重算，也禁止沿用失效构建图。锁定 AOSP 17 打包工具及 SHA-256，禁用会改符号链接权限的 Ubuntu `mkfs.erofs 1.7.1`。
5. **禁止无上限离线攒大包。** 当前单变量过门禁且已有刷写授权就上机。失败保留最小复现、原始错误、`git diff` 和下一项判别实验。同一错误连续两轮没有新证据就停止该路径，禁止第三次叠补丁。遇到外设或人手依赖先挂起该项，继续独立任务，不能悄悄把红项标绿。
6. **息屏保电。** 编译和分析时保持息屏充电，监测 MM8013。桌面滑动通常只需短亮屏 10–30 秒，长时呈现和其他必须亮屏的验收按真实测试时长执行。无人不放音。热态、供电条件和刷新率要随数据一起记录。
7. **省上下文，不省审查。** 主力独占编译、设备、刷写和提交。隔离任务卡只给一个目标、允许路径、退出条件和验收判据。摘要最多 20 行，只报结论、差异、实测值、阻塞项与证据位置。任务回执不算完成，主力必须核对实际 diff 和关键原始输出。

## 开工必读 B · 专门针对 GPT 的「反防御性编程」硬铁律

**GPT、主力和协作者同样受约束。每次写代码或脚本、审 diff、打包前逐条自检。下发修改任务时在任务卡内写明以下五条，不能只给对方一个它读不到的文档路径。** 保留必要的输入校验、错误传播、资源释放、安全保护和协议规定的超时。禁止用额外逻辑掩盖故障。

1. **单真源 + 快失败（Fail-Fast）。** 路径、驱动与依赖以真实硬件和原生接口为准。失败记录精确路径、实际参数、原错误码与适用的 `errno`，向调用方传递失败。禁 `|| true`、`2>/dev/null`、吞异常、静默 fallback 到旧路径/旧镜像、读失败写 0、只打 warning 后返回假 `0` 或假 `ScopedAStatus::ok()`。操作失败不得提前更新成功缓存或发布成功事件。
2. **替旧必删旧（净减法）。** 替换时同步删除旧实现、死分支、旧配置、旧 `.rc`、旧 VINTF 声明和确认无消费者的 `.so`。禁止新旧路径用 `if/else` 长期并存、注释旧代码留后门。替换类提交只加不删直接打回，必须列明删除项与消费者核对结果。
3. **禁止包装脚本套娃。** 优先用 Soong/Ninja、`init.rc`、`ueventd`、SELinux、原生 HAL、板级 RRO、Kconfig/DTS 表达。禁止额外的 Python/Shell 胶水层、常驻轮询守护、`on boot stop`、`chcon` 固化、启动后 `blockdev --setrw` 或批量 `setro`、文件系统叠挂、二进制 hex-edit、伪造 sysfs、假 HAL、全局换库、用电池冒充 SKIN、批量 `audit2allow`。基准与临时诊断脚本留在主机 `D:/capture/`，不得打进 boot/vendor。
4. **禁止盲目重试掩盖竞态。** 禁止固定 `sleep` 赌时序、`for + usleep/sleep` 循环等节点、反复重启服务或重刷碰运气。按真实依赖用 `deferred_probe`、`ueventd`、`init` 触发器、`epoll`/`inotify` 或完成事件。硬件协议要求的有界重试须有规范依据，耗尽后原样报错。
5. **禁止只验“无报错”假绿。** 每项改动同时验正常路径的真实状态变化、异常路径的明确失败和退出后的状态恢复。负例用安全可控的测试输入，严禁破坏真实设备制造故障。缺少负例就标未验。Wi-Fi 必须保留真正过期的过滤，Codec2 配置失败不能报告尺寸更新成功，性能必须同时验交互响应和静置频率、电流回落。

**每次交付都在现有报告内加一行自检**，写明唯一真源、删掉的旧项、原生接入点、就绪事件、正反例证据。任何一项不适用要简述原因，禁止只写“五条通过”。六层门禁必须在打包前自动复跑现有 287 条规则，出包后补 `fsck.erofs`、实际标签与镜像哈希，刷后再验真实消费者。缺测试、缺证据、规则未执行均不得报通过。

## 一、从真实现场接手

- 2026-12-15 只读复核时，设备在 A 槽，Android 已启动，SELinux 为 Permissive。Git 分支 `exp/a17-qpr2-batch3`，最后核实的 HEAD 为 `89d2d5942`，较 `bddb415de` 多 30 个本地提交。保护板级 `sepolicy/vendor/file_contexts` 与 `hal_tb371fc.te` 两处未提交修改，单独审查，严禁清理、夹带或直接扩权。
- **机主亲测指纹已好。** 保留 Goodix AIDL、QSEE、Gatekeeper、ION heap 27/19 保护及现有凭据。后续只查回归，不删 PIN、不清指纹、不重做录入。音频按机主最近反馈保留，禁止无人放音或最大音量试播。双摄已有预览和有效 JPEG 证据，首开对焦、白平衡、录像和闪光按独立项目记录。
- **流畅度未过，且机主明确反馈桌面严重卡顿。Wi-Fi 漏网已复现。充电功率未确认。硬解只通过部分短测。** 临时 live Enforcing 不代表冷启通过。当前不宣布 M3/M4 全绿。禁止沿用“全过”“唯一瓶颈”“已满血”等未经本轮证明的结论。
- 工作树 `<HOST_HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution`，板级 `aosp17/device/lenovo/tb371fc`，补丁 `aosp17/patches`。WSL Ubuntu-24.04，AOSP `/mnt/aosp17/aosp17-qpr2-work`，核查内核树 `/var/tmp/tb371fc-sync-1207-build/src` 与实际统一构建所用提交及补丁序列一致后再动手。平台工具 `D:/TB371FC/platform-tools/`，证据根 `D:/capture/`。
- 上一次记录的组合如下。先在本机复算，再核对设备实际运行版本与可用回退文件。路径与哈希是比对依据，不是自动刷写命令。
  - Boot73，`D:/capture/TB371FC-20261214-M3/boot73/boot-pd73.img`，31,608,832 B，`dbec30bac916058c7072bffc770e1df25ab9bfd20b0d0f4582f3910e23db3a0c`。
  - 最后同机精确回读的 Vendor，`D:/capture/TB371FC-20261215-VENUS10/vendor-venus10-04.raw`，109,203,456 B，`253e3910f96563f04c1c878d4dd771355b622c968dc2cd584f5ae9c5d4c4fcf3`。
  - 上一版对照 `D:/capture/TB371FC-20261214-SMOOTH/vendor-smooth05.raw`，`ea61a6a655512ac09bba571c0776377c35027d6e74317ab643f9625017dbb514`。它有卡顿记录，不能直接当性能良好基准。
- 开工先保留熄屏断网现场，再做其他测试。读 git status、HEAD 和最近差异。对 `D:/TB371FC-Kernel-Evolution` 的 `Qinyibo/TB371FC-Kernel-Evolution` 只查当前任务相关增量，按需 fetch，参考 `codex/third-party-os-base`、`collab/ack618-usb-bugfix`。不切主工作区，不整包照搬，网络慢不挡本地实测。

## 二、P0 两件事必须收口

**先抓会消失的 Wi-Fi 证据，再立即抓当前桌面基线，两份都要在首次刷写前拿到。先修扫描时钟，再集中解决桌面卡顿。** 两项独立改动、单独验证。某项遇到真实阻塞时推进另一项。已有基线可复用，不反复整盘搜索。

### P0-A 让平板稳定发现、连接和找回机主已保存的 5 GHz 网络

1. 现成证据已锁定到扫描结果年龄异常。此前连过 5745 MHz / 信道 149，RSSI −30 dBm。熄屏本地断开记录 `reasonCode: 4 locallyGenerated: true`，尚未查明最初断开的触发者。断开后多次后台 PNO 报 `reason: -3 description: not supported`。主动扫描时其他同信道网络可见。目标在 `iw dev wlan0 scan dump` 中约 −33 dBm、距今 964 ms，`dumpsys wifiscanner` 的 Latest native scan results 却显示年龄 >1000 秒，Latest scan results 和 `cmd wifi list-scan-results` 均遗漏。该轮平板 uptime 约 24045 秒，目标 AP TSF 约 17366 秒，日志同轮过滤 7 条。只在本地按 BSSID 对齐，报告用代号，禁止公开 SSID、MAC、密钥或完整周边网络列表。
2. 第一优先验证时间基准。按单次 scan completion 同步取内核 BSS、原生扫描列表、框架列表、连接选择日志及单调时钟。核查 nl80211 原始属性 `NL80211_BSS_LAST_SEEN_BOOTTIME` 有无、值及单位，与 AP TSF、beacon TSF 和本次 scan start 对齐。扫描完成按事件判断，不能固定等几秒看缓存。现机日期有跳变，不用墙钟跨层比较。
3. 重点源码已查好。内核 `drivers/net/wireless/ath/ath11k/wmi.c:ath11k_mgmt_rx_event` → `net/mac80211/scan.c` → `net/wireless/scan.c` → `nl80211.c`。A17 `system/connectivity/wificond/scanning/scan_utils.cpp:203–218` 在无 BOOTTIME 时改读 AP TSF，`packages/modules/Wifi/service/java/com/android/server/wifi/scanner/WificondScannerImpl.java:406` 按本机扫描起始时刻过滤。若证实接收端漏填，按 mac80211 契约在驱动收到 beacon/probe response 的正确位置提供真实本机 boottime，核对字段共用和单位，覆盖正常扫描与休眠恢复。不得把 AP TSF 当本机时间，不给旧缓存盖当前时间，不放宽 Android 过期过滤，不改 framework、不硬编码 SSID/国家码/信道，不靠切 Wi-Fi 或周期扫描维持。
4. 第二个独立问题是熄屏重连。现机 `cmd overlay lookup com.android.wifi.resources com.android.wifi.resources:bool/config_wifi_background_scan_support` 返回 false，而内核宣告 16 个 sched scan SSID 和 16 个匹配集。核 `WifiGlobals.java:580`、`WificondScannerImpl.java:460` 和 Wi-Fi 资源 overlayable。先验证固件、驱动、wificond 确实能启动计划扫描并上报命中，能用才通过标准 Vendor RRO 准确声明支持。记录 PNO 启停、唤醒、命中、关联和功耗。不能仅凭资源为 true 判过。初始断连另查 beacon loss、固件、WoWLAN、AP 侧记录和省电时序。
5. 验收建议用目标持续在场且内核新鲜可见的 10 个独立有效扫描周期，分别报告内核命中、Android 可见、自动关联、DHCP、DNS 和 HTTPS。必须包含 AP TSF 小于平板 uptime 的反例，重启平板暂时恢复不算根治。若 AP 时钟条件暂不可得，保留未验标记。真实熄屏失联后自动找回另做 3 轮，严禁用手动扫描冒充后台自愈。不要求机主改路由器。

### P0-B 桌面严重卡顿必须按机主实际场景修

1. `D:/capture/TB371FC-20261214-SMOOTH/` 中 `sysui_base.json` 与 `smooth05_144hz.json` 都测了 144 Hz 通知栏。卡顿帧 219/744（29.44%）→ 263/609（43.19%），P50/P95/P99 从 22/38/73 ms 变成 29/42/46 ms。P99 有改善，不能宣布整体达标。文件名带 144 的 smooth02 实际为 60 Hz。严禁拿通知栏代表 Launcher，严禁把累计 GPU missed 或一次 client composition 当唯一根因。
2. 固定当前原生分辨率、方向、刷新率、动画倍率、负载、温度区间与亮度。首测 Launcher 左右翻页、手势返回桌面、最近任务切换，再测通知栏与设置列表。每场景预热后至少 3 次相同动作，分开报告。用短窗口 Perfetto FrameTimeline 对齐输入、主线程/RenderThread、SurfaceFlinger、GPU fence、DRM present、vblank、CPU/GPU 频率、热限与 IO。记录真实显示模式、帧数、deadline miss、P50/P95/P99、最长连续漏帧和输入至首个可见响应。自动注入只测软件段，真实手感留机主确认。采样时停止无关扫盘与长编译。
3. 从最慢帧倒查实际等待。审 `b6b1304eb` 的 cpuset、powerhint、时序与 cursor，区分 Launcher 主线程、合成、GPU 和提交等待。若涉及 HWC，查逐层 composition type、拒绝原因、DRM plane、带宽、format/modifier、同步栅栏和双 DSI。只有证据指向时才测 LINEAR/UBWC 或 SkiaGL/SkiaVK。先前出现过竖条、半屏花屏，必须核画面完整。复核真实 speedbin、OPP、Power V7 INTERACTION/ADPF 和空闲回落，禁止猜测 3.187 GHz 必然可用。核实设置开关及 60/72/120/144 Hz 实际可用档位。
4. 每轮只改一个能解释数据的因素，同场景 A/B，必要时 A/B/A。不得降分辨率、强锁低刷新、调快/关闭动画、锁频、超频、抬温控、关闭模糊或 VSYNC、强制所有层走硬合成或隐藏日志来换分。禁止常驻 `performance`、抬高常驻 `scaling_min_freq`、全局拉满 `uclamp.min`、关闭 `thermal-zones`。只允许交互窗口瞬态提频。切换渲染后端前必须核同场景 P95/P99、卡顿率、功耗、内存、花屏和闪退。144 Hz 每刷新约 6.94 ms，按真实帧期限判定。建议工程目标为稳态桌面滑动 FrameTimeline 卡顿率 ≤5%、无反复长停顿，返回桌面和多任务也要量化改善。门槛是目标，不能冒充已有成绩。无对照或主场景变差的改动不保留。机主仍明显感到卡，专项保持未过。
5. 两轮同假设没有新证据，立即停止该尝试，给出最慢帧时间线、排除项和下一条区分度最高的实验。不要再把性能任务悄悄换成视频攻坚。

## 三、P1 把已有成果验实

**图形栈完整性**　P0B01 之后新增必修项。按 `aosp17/vendor/lenovo/tb371fc/README.md` 的 P1 图形栈清单分别验收 Android 应用能力识别、Mesa Freedreno/Turnip 驱动完整性、同机 OpenGL ES 与 Vulkan 游戏持续性能。不能用版本号、能进桌面或短跑分代替实测。保留两章开工纪律，P0 流畅度主线优先。

**充电**　从 P0 起可顺带只读采集，缺外设不阻塞。区分电脑 USB、USB-A、C-C 固定 PD、PPS。记录充电头能力、线材、SOC、温度、协商档位、VBUS 和实测输入电流、MM8013 电池侧电压/净电流与符号、亮灭屏负载、拔线状态、温控回落和持续曲线。分开报告输入功率与电池净功率。不能用 Charging、允许电流、标称 24/33 W 或开了 PPS 代替实测。无可靠测量就标未确认。禁止提高保护阈值或强拉高压。拔线仍显示充电、低电量与关机充电另验。

**Venus**　保留开源 Codec2 V4L2、P010 + minigbm 和 drmhwc 去刷屏成果。现有 `TB371FC-20261215-VENUS10/build_and_gen.sh` 只生成 30 fps × 0.4 秒，`c2_hevc_e2e_probe.c` 为指定解码器、无 Surface 的短探针。1080p → flush → 4K 各 12 帧、Main10 P010 12 帧和 EOS 有记录，只证明短路径。按以下顺序复核。

- 先查 `aosp17/patches/v4l2_codec2-0001-p010-and-hevc-main10.patch` 第 84–94 行。DRC 先验证 config 返回值、failures 和实际尺寸，再发布 configUpdate 与更新缓存。失败应正确传递，不能让相同尺寸的下一次更新被跳过。把探针成功条件收紧为期望帧数、正确尺寸格式、EOS、时间戳和内容检查。
- 复用已验证数据，核对 AVC/HEVC × 1080p/2160p × I/IP 的 288 帧参考结果与当前版本是否一致。补真实 Surface、默认选码、重复打开、seek、flush、分辨率双向切换、EOS、错误输入、编码与回解。用实际播放器复核 B 站 1080p 切 4K，记录实际流、codec 名、 CPU、掉帧、音画同步与日志速率。无人时不外放。
- 分测 4K30/60/120，核素材真实帧率，持续至少 60 秒，区分解码吞吐、呈现帧率、丢帧及热降频。Main10、HDR10 元数据透传、屏幕 HDR 显示是三个结论。核 BT.2020/PQ、dataspace、色彩范围、HWC 与面板能力。原短测 color-standard/transfer 为 0。没有硬件能力或证据就如实限制 XML 声明，禁止用宣称上限凑通过。

## 四、剩余里程碑

- 已有功能按变更影响回归。保留 UFS 早期挂载优化、高通 GPT 后端 AIDL Boot Control 成功位、ADSP/SLPI 原生时序、41 路传感器、Rust 背光、btlinux、四扬声器旋转与 WCD938x、原生 cpustatsd 八核 BPF、Health V5、Power V7。复核 zRAM 重启自启、内存限额、MGLRU、UCLAMP、唤醒锁、Doze 与 s2idle。只在证据指出回归时重开。
- 外设集中验收 USB3/PS5169 正反插、DP、OTG、双向大文件哈希、USB-C 音频、A2DP、HID、exFAT、microSD、手写笔与 POGO。人工项目合并一次清单，不能拖住自动任务。
- M5 在机主允许进入正式 enforcing 阶段后，从**最新已验源码**重建，按最小权限审 AVC，核 checkpolicy、secilc、neverallow。正式冷启复测解锁、槽成功位、VINTF、全部关键 HAL 与 P0，清除临时调试项。跑 20 次睡醒、20 次旋转、10 次 Wi-Fi 开关，记录新增 crash/tombstone、温控与待机耗电。关机充电闪烁光标、真正断电冷启、B 槽与 OTA 回滚单列，需现场或专项权限再做。
- M6 把旧 raw 提取重打包流程退出正式构建。核对 89d2d5942 三份补丁确实进入统一构建，锁定工具与闭源来源、逐文件 SHA-256、公开原厂版本及提取脚本，核全量覆盖。由 kernel、device_lenovo_tb371fc、proprietary_vendor_lenovo_tb371fc 干净树冷编 boot、vendor、systemimage，列清字节差异，能编译与可复刻分开报告。不得因编出 systemimage 就刷入。

## 五、执行、授权与交付

- 主力负责技术决策、验原始记录、集成、编测、设备和提交。DeepSeek 只做隔离且可验的源码任务，按当前工具与 AGENTS.md 授权使用，不传私人会话、凭据、原始网络清单、照片或指纹。任务卡写清目录、允许文件、输入、验收、退出条件，摘要限 20 行。只接受已完结且经主力复核的结果。禁止两个执行者同时碰设备、构建树或输出目录。
- 禁止 qcacld、libcld80211、旧 QTI C2/OMX、KGSL/ColorOS 兼容桥、android-guard、tb371fc-autoconfig.sh、pack-ack618-ufs-cloud.sh。禁止改上游 framework 或全局共享库。原生资源 RRO 与文件系统叠挂严格区分。保留已批准的必要专有输入及四个 C208 QSEE 监听库，新增闭源件需单独批准。禁止写 TFA MTP。
- 沿用已有 287 条规则并核实当前适用范围。每张候选校验最终 Kconfig、DTB、同源模块交付及 CRC、64 位 ELF/16 KiB 对齐及依赖、真机与离线 checkvintf、真实 HAL 消费者及 SELinux 标签。仅限已核准逐模块 4 KiB 例外，禁止放宽全局检查。0 unlabeled，vendor ≤580,661,248 B。任何不满足项明确挂起，不能涂绿。
- 写入前明示序列号、spinel、A 槽、解锁、成功位与重试余量、MM8013 电量电压、基底/新镜像/回退的完整 SHA-256 与大小、差异及精确回退命令。常规 ≥10% 且 ≥3650 mV，低电应急恢复仅在专项授权下 ≥5% 且 ≥3550 mV。只在用户已授权的执行会话内刷机。常规单变量单分区，boot_a 只用 bootloader Fastboot，vendor_a 只用同机 TWRP 推送、核对目标、写入、按精确字节 SHA-256 回读。跨分区迁移需明确授权，两包同过门禁。90 秒异常只取现场，不自动重刷。
- 严禁动 system_a、dtbo、B 槽、bootloader、super 整盘、misc、手写 GPT、擦改 /data 或 /metadata。禁 formattable，所有 GOLD 不动。禁用 d2d387ce、bf511217、5cffe686、d216aa2d 故障基底，不混 A16 RC6。禁止 reset、强推或覆盖他人未提交工作。真机通过且复核 diff 后本地原子提交，不交镜像、out、隐私日志或失败尝试，不 push。
- 每轮只用 `[[TB371FC-REPORT]]` 给出“改动与删除项、证据及反例、门禁、哈希与提交、剩余唯一主要卡点、下一步”。按“机主确认 / 真机实测 / 局部通过 / 待验证 / 回归”分列。严禁把执行次数折算成完成度。人手、外设、授权不足的项目单列，继续独立工作。两轮同错误无新证据就停止该路径，报告日志和 diff。收到本提示词并获执行授权后从两项 P0 的原始现场开始。
