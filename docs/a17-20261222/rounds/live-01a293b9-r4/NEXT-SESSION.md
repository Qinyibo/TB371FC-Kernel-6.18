# TB371FC 历史专项记录

原机为联想小新 Pad Pro 12.7 2023，spinel / SM8250-AC / Adreno 650。本文记录早期复现与方法。当前从 `live-1221-fc-r5\ANTIGRAVITY.md` 进入，优先 #23，实装与回退见 `BASELINE.md`。

## 项目初心，优先于赶进度

**原生化，不加胶水层，不糊屎山代码。**

我要长期稳定、流畅、干净、易移植、社区可复现的原生 AOSP 17 QPR2 + ACK 6.18.65。先用实测找第一个出错的环节，再查 AOSP、ACK 和上游已有实现。让负责这项功能的原生组件修好它。优先复用，删掉已证实多余的重复逻辑。保留单一真源，失败向上传递，资源由持有者成对释放。只保留有真实硬件依据的板级差异和核准且无法替代的专有件。C17 与原厂系统只供同机对照。

每项改动小、独立、可复测、可回退。禁包名特判、全局吞配置变化、改第三方 APK、外挂服务、常驻保活、自动点按救场、固定延迟掩盖竞态、叠挂、二进制改写、虚报能力或牺牲安全和温控。修好一个应用也要检查其他应用是否受影响。若真实边界在第三方代码，给出能复现的证据和正确归属，继续找合法通用解法，不能为赶明早交差污染框架。

## 开工和并发

1. 在原台式机读适用 AGENTS.md、E:\TB371FC-Repair-1219\MASTER.md，进入该目录运行 .\NEXT.cmd show。以下项目路径均相对这个目录。只读当前卡和必要证据。确需总览时只看 OFFLINE-REVIEW-MERGED.md 开头九项表。不要加载旧聊天、原报告全文、全量目录或重新打包 hdr-bundle。
2. 交接时 NEXT 无 active，#47 已 park 为 blocked，原操作者 Codex-01a293b9-r4 的 WSL 构建锁已释放。Windows 可能仍有 fetch47.py 下载独立公开源码。先核当前主机、操作人、进程、日志、队列和锁，防止重跑或误杀。原救援 WSL TB371FC-Rescue-1219 仅确认空闲后独占使用。禁访问故障 D 盘，禁直接打开 ext4.vhdx。同一构建图只能有一个作业，内核 -j12，AOSP 增量 Ninja -j4，不清 out。
3. NEXT 按现状使用唯一 Owner。已有卡非 ready 时用新证据 resume 再 claim，关键动作前后 note，通过才 finish，受阻 park 后切项。若另有在岗 Owner，核实退出后再 handover。汽水音乐没有独立卡，单列工作记录，不借用无关卡或改 queue.json。没有 ready 卡也要推进机主明确交办的工作。一次只改变一个变量，连续两轮无新证据就切换独立项目，随后回到首要问题。
4. 默认无人静默。Android 有线 ADB 上线立即恢复已配对无线 TLS，动态发现端口，核同机、同 boot_id 和 adbd，再固定 transport。尊重手动关闭，不开 5555，不保活。不自动解锁、不代点授权、不拍摄、不点灯、不发声、不读取私人消息或上传原始日志。可在已解锁且静默条件下中断并重启汽水音乐、运行无权限无网络的独立复现 APK，完成后只卸载本轮测试包。保留用户数据和设置，临时测试状态要核实恢复。缺实机条件就继续源码、构建和离线对照。
5. 本轮 #23 由接手人按 BASELINE.md 实测，核对镜像和回退后直接分步刷写 boot_a、vendor_a，立即验收。

## 早期专项 · 汽水音乐横屏冷启动

**明早我最希望看到的是拿起横着的 Pad，直接打开真实汽水音乐，主页自动出现，底栏能正常切换。** 这是反复可复现的问题。旋转后恢复、点一下“音乐”、后台热启动正常、复现 APK 通过都不能作为修复验收。

- 优先读 <HOST_HOME>\Documents\Codex\2026-12-20\tb371fc-android-17-qpr2-ack-6\outputs\Startup-Review.md 的结论与实测表。必要时复用同目录 StartupProbe.zip 和 FirstPage-AndroidX.zip，已有 72 组及 12 组对照。旧测试脚本只作参考，核对路径、包版本、授权、端口和恢复动作，禁止直接照跑旧现场参数。
- 旧测在 ROLE03 上，现为 ROLE03B，先复测。旧 APK 为 com.luna.music 22.0.0 / 100220030，targetSdk 30。横启由 BEHIND 运行期请求 PORTRAIT，sw866dp → sw521dp，WM changed 0x0d80、handles 0x47fb，未处理 0x0800。首次分桶上报晚约 62 ms，但仍跨 533、592、600 三个真实阈值。重建后仅约 61 个视图，业务容器空。竖启自动挂首页。横屏按下标记已命中，未证明私有回调如何退出。健康与故障均可有 BufferQueue 1024 日志。
- 对齐首次配置、方向请求、资源分桶、重建、状态保存恢复、业务首帧和输入。查真正的通用缺陷，保护合法跨桶重建、旋转、多窗、语言、密度、RTL 和旧应用适配。不要把延后判断、禁止重建、全局强制横屏或单包兼容开关当成正式方案。对照原生上游行为，证实框架有错才改所属组件。
- **验收标准** 建议修前至少复现 2 轮。修后在同一候选上，先横屏再启动，保持横屏直到业务首页自动挂载，连续 5 次独立冷启均通过。每轮核旧进程已退出、新 PID、COLD、实际显示方向、业务容器有内容、首页可用。首页出现前不点击、不转屏。出现后测试底栏切换和返回。再测竖启、旋转、后台恢复、同类旧 target 应用和有 sw600dp 资源的自适应样例。保存脱敏统计和失败轮次。没有健康同类实测就标未测，不能声称所有应用已覆盖。

## #17 图形能力与 #23 原生显示、HDR 早期现场

**当前实装** 以 BASELINE.md 和现场为准，AOSP 17 QPR2 CP4A.261205.010，ACK 6.18.65。以下为交接时 SHA-256。BC12、UG35、LED26 和 ROLE03 均不能直接当成本轮回退件。

| 分区 | 当时基底 | SHA-256 |
|---|---|---|
| boot_a | ROLE03B，31,666,176 B | a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7 |
| vendor_a | PHOTO25，110,546,944 B | af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515 |
| system_a | MEDIA32，回读基准 | c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf |

- #17 旧基底实测 Turnip Vulkan 1.3.359、178 扩展、GLES 3.2 和离屏回读通过。按当前实机重新核版本、独立应用上屏呈现、Profile 必选项差距和 Mesa 文件描述符告警。不得虚标 Vulkan 1.4。按需看 native35-01a291a2-r3\17-vk-summary.log、17-gpu-live.log 和 17-cap.log。
- #23 先核同目录 23-bpc.log、23-drm-live.log、23-sf.log 及 native-stage1\live-probe\REPORT.md。旧测 DSI-1 的 output_bpc Maximum 为 8，SF 仅 NATIVE 和 HDR_TYPE_INVALID。P010、RGB10 输入、10 位解码、色调映射、8 位抖动、HDR 元数据、面板实际输出分开验。可稳定输出优质 SDR 映射也要如实记录。

### Gemini 的 dither 候选，按以下步骤验证

1. 核 native-stage1\patches\0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch，SHA-256 f718f89dcd56316ad398d5a93f5ab8332587c92a21e1a0c84451848550c8af7d。历史工作树 /root/ack-net.A9YKhA/build/src 内 drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c 的 SHA-256 为 86b928932ac86223e830a8ac57049c21761bea6d7c950d38584b402b9c254e2c，旧 out/.config 的 CONFIG_DRM_MSM 与 CONFIG_DRM_MSM_DPU 为 y。先验证实际源版本、配置、补丁链、工具链、模块和打包方式，在隔离副本重新跑 git apply --check 并记录退出码。找不到可证同源的树则记 NOT_FOUND，不猜。
2. ROLE03B 是在既有 boot 上更新 tcpm.ko，不能凭单个 commit 认定整个旧 out 与实装相同。查 live-01a293b9-r4\role03 的 0001、0002 和 role03b 的 0003、manifest.json、flash-plan-b.md。保留 #03 的 tcpm.ko，SHA-256 7dfb028088f8787a8ceb2390f3da3f20485efb68a2ca43a7ec878c56b39a317b。核模块 ABI、DTB、ramdisk 和镜像布局，先做未加补丁的可比基线，再单独加 dither。不要直接使用旧 TCPM 打包脚本构建新内核。
3. 原厂 DTBO 线索为 24 bpp、DSC 1.1、8 bpc、压缩 8 bpp、hdr-enabled，原始 peak-brightness 4200000、blackness-level 3230，primaries [14500,15500,32000,17000,15500,30000,8000,3000]。先核单位、映射及本机面板对应关系。不要虚报亮度、色域或 HDR10/HLG。核 DPU catalog、DSI、DSC、DRM、HWC、SurfaceFlinger 到面板的真实链路。CTM 不能证明有完整色调映射，禁止强开不存在的 DSPP .gc，不改面板初始化、144 Hz 时序、DSC 参数和背光。
4. 候选只给 _dpu_encoder_setup_dither 加 case 8，四通道均设 8、temporal_en=0。源码中 DSI 调用取 connector->display_info.bpc，须核运行时实际传入值、hw_pp->ops.setup_dither、pingpong 0x30e0 及是否被后续配置覆盖。dither_depth_map[8]=2 可推出预期 PP_DITHER_BITDEPTH=0xAA。Maximum:8、预期寄存器值和实际执行是三件事。不得靠直接写寄存器试错。
5. boot-dither-01.img 是 ROLE03B 上的独立对照。后续在当前已验 AB30 基底合入抖动，增量编译、核验、实装和复测，回退到本步前的镜像。
6. 实机前后按同内容、同亮度与刷新率比较灰阶、色带、噪点、闪烁、144 Hz、HDR10/HLG/SDR 切换、亮度阶跃、休眠恢复及拔坞 ADB。复用 native-stage1\scripts\probe-audio-and-hdr-live.ps1 时注意原脚本写死 live-probe，使用独立输出副本保留历史证据，多连接传 -TargetArgs "-t <编号>"。音频项须有正在播放的实证，无人时不要主动放音。视觉和实测缺哪项就标哪项。补丁可应用、编译成功、8 位色带改善均不足以宣称 HDR 直出。

## #47 单独处理投屏后通知栏下拉失效

按机主观察，只有镜像投屏后才遇到。正常桌面下拉通过不能结案。依次留投屏前、弹窗、镜像中、退出后同次启动样本，比较顶边左右、单指、双指、横竖屏、无键盘、多显示器。模拟显示只能辅助定位。无实体投屏条件就继续技术准备，不等机主、不代点投屏授权。

按需读 live-01a293b9-r4\shade47\native-build\HANDOFF.md 和上级目录 SystemUI-47-DEX.md。故障时完整输入已到 SceneContainer，未见 gone → shade。追踪 collector 的 owner、contentKey、启动、emit、读表、退出、就绪和策略，区分未重启、旧退出覆盖、合法或异常过滤为空及其他拖拽拦截。保留合法空动作和退出清理。不得凭静态竞态直接定因，禁止用 expand/collapse 代替修复。只在同源、签名、兼容及可回退路径都已核实且符合授权时测试原生修复。

## 最后优化流畅度，明早交付

- 前面各项稳定后，选固定的非隐私场景和相同温度、刷新率、负载，测冷暖启动、桌面切换、列表和通知栏。用 FrameTimeline、Perfetto 或 SF 统计对比每轮首帧、P95/P99 帧时间、错过截止帧和温升。定位 CPU、GPU、合成或 I/O 瓶颈后一次只改一处。不能靠关动画、锁频、保活或绕温控刷成绩。无可重复收益就撤回。
- 保留已验 #03 拔坞回连、#36 双面外屏和 #26、#39。#33 电脑直连 USB 2.0 已接受，不重开。相机保留机主验收的 8 MP，充电暂停，无线唤醒只接受纯硬件。不要扩展到无关任务。
- 每项记录已验证事实、推断、未验证项。明早的第一句话回答真实汽水音乐横屏冷启通过几次、失败几次、是否需要人为干预。再报 #17、#23 当前真正达到的显示能力、#47 投屏后验证和流畅度数据。列出已在机生效、仅完成构建、仍受阻各项，附脱敏证据路径、可复现改动、校验值和回退步骤。不要把临时恢复、测试样例通过、单次未复现或仅有编译产物称为实机修好。
