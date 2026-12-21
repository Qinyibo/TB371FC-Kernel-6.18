# TB371FC · ISSUES
修订 249 · 2026-12-17T02:06:37+08:00 · 由 hub.py 生成，禁止手改

### #04 QMP 初始化超时和 PIPE 时钟重复关闭 · 待推进
QMP01 在 MEDIA32 重启后运行正常：模块 Live、USB/键盘/触控板在线，无重复关钟告警；带坞 DP 首错复测待条件
下一步 → 安全条件下带坞/DP 复测并观察重复关钟告警；异常回退 boot-kb01
关联证据见 D:\capture\TB371FC-20261216-OpenCode\04-qmp\post-boot-20261216-check.txt

### #43 异常重启后没有上一次的末期记录 · 待推进
已完成 #43 持久日志方案只读评估（pstore/ramoops/RP01 结论、PSTORE_BLK/PMSG/FTRACE 当前配置与约束、主机转发唯一安全补充）；未改配置/DT/分区/设备，待专项授权
下一步 → 无跨重启持久后端授权前不做新持久化修改；下轮异常现场用主机侧实时转发并保留原始证据
关联证据见 D:\capture\TB371FC-20261216-OpenCode\43-boot\persistent-log-backend-audit.md

### #36 HDMI 完整能力和持续热插拔 · 待推进
已完成 Gemini 指出的 #36 v2 回滚边界修正与隔离编译；未真机/未刷写，待再次复核与安全现场
下一步 → 保留v2隔离候选；现场带坞测试须等待#04/#36安全条件、回退与Gemini刷前复核
关联证据见 D:\capture\TB371FC-20261216-OpenCode\36-hdmi\dp-ctrl-v2-result.md

### #05 拔坞或接回电脑附近异常重启 · 待推进
已完成 #05 离线证据审计与假设对照；无同轮决定性日志/复位源证据，未做猜测性源码或策略修改；待用户安全现场采集
下一步 → 保留现有隔离候选；带坞/拔插相关仅等待用户安全条件，不自动操作设备
关联证据见 D:\capture\TB371FC-20261216-OpenCode\05-boot\dock-replug-reset-offline-audit.md

### #HALL 键盘合盖与输入注册 · 受阻
已完成#HALL原生集成位置离线审计与现有隔离候选哈希复核（#36/#03/#10/#01/#MEDIA32/PPS-Feedback01全部匹配）；整体仍受阻于#04/#36带坞DP/DSI休眠恢复安全条件，未启用旧服务/未改源码
下一步 → 待#04/#36修复与安全现场后实施产品化Hall桥并先无坞验收；旧/data/misc服务保持禁用
关联证据见 D:\capture\TB371FC-20261216-OpenCode\HALL\hall-native-integration-audit.md

### #APEX bootstrap-apexd-failed 启动异常 · 受阻
已完成 #APEX apexd-bootstrap 源码失败路径与只读诊断清单核对；仍缺失败启动原始日志与复位源证据，源码/分区未改
下一步 → 等待下次异常现场或专项授权实时采集；与#43/#05分开跟踪，不自动重启
关联证据见 D:\capture\TB371FC-20261216-OpenCode\APEX\apexd-bootstrap-source-audit.md

### #47 横屏左右两边都不能下拉 · 受阻
离线候选/测试设计已有并核哈希；缺framework/InputDispatcher编译与专项授权，未上机，按规则标记受阻
下一步 → 等待专项授权与隔离编译/真机安全条件；禁止与 #04/QMP 候选混刷
关联证据见 D:\capture\TB371FC-20261216-OpenCode\47-input\input-candidate.md

### #MEDIA32 32 位 mediaserver 崩溃 · 已验
已修复并真机验证：BoardConfig 启用 TARGET_DYNAMIC_64_32_MEDIASERVER（提交 06eacc849），最小 EROFS 手术写入 system_a（回读 c1861cbf...）；启动后 mediaserver64 以 u:r:mediaserver:s0 稳定运行，静默 H.264/NuPlayer 解码 35 帧通过、无 gralloc-mapper SIGABRT/新 tombstone；双路 ADB 同启动恢复；回退 RC9 raw/sparse 保留
下一步 → 后续按题号继续 #47/#04/#03/#43 等；#04 仍需带坞安全条件复测，#47 需授权编译上机，#43/#APEX 缺跨重启日志条件
关联证据见 D:\capture\TB371FC-20261216-OpenCode\MEDIA32\postflash-verify.md

### #01 电脑向平板传大文件时停传 · 待推进
已完成 #01 离线证据审计与基于当前 QMP01 的 LPM02 隔离候选构建静态验证；未刷入未上机；现有证据仍不足以断定 LPM 根因，需安全条件下单变量多轮对照
下一步 → 等用户/安全现场和刷前 Gemini 复核；对照记录亮/熄屏 1GiB 双向哈希、空窗恢复、吞吐与功耗；禁止分块续传/保活冒充修复
关联证据见 D:\capture\TB371FC-20261216-OpenCode\01-usb\lpm02-candidate.md

### #03 拔坞后有线 ADB 偶发不能自动恢复 · 待推进
已完成 Gemini 要求的 #03 IRQ/清理静态核对并通过；隔离诊断补丁保留，未上机/未改源码
下一步 → 等待安全现场采集 DWC3/PHY 诊断；core.c soft_reset 返回值另列单变量；禁止脚本重置/物理拔插
关联证据见 D:\capture\TB371FC-20261216-OpenCode\03-dwc3\gemini-followup-static-check.md

### #02 视频与坞内 USB Hub 共存 · 待推进
已完成 #02 离线证据与源码边界核对；确认 DP 出图与坞内 Hub 共存失败/端口 Polling 事实，区分 FSA4480/PS5169/USB2 路径与 QMP 版本差异，未做猜测性修改；待安全现场连续取证
下一步 → 等待用户安全现场/带坞条件按报告最小取证；保留现有隔离候选，不自动带坞测试或刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\02-dock-hub\dock-hub-offline-audit.md

### #06 电脑直连能传数据，偶发供电离线 · 待推进
已完成 #06 离线证据与源码核对；确认数据/ADB与Type-C供电路径独立、观察器online=0的寄存器判据、PMIC中断链正常对照与异常缺口、APSD FLOAT 1600mA 相关风险；未做无依据策略修改，待现场同次取证
下一步 → 异常复现时按报告只读采集并对照；如条件允许再做电脑口 Vbus/电流表与 APSD 分类单变量验证；保持不写 PMIC/泵禁用
关联证据见 D:\capture\TB371FC-20261216-OpenCode\06-usb-power\usb-power-offline-audit.md

### #07 电源键偶发无法唤醒 · 待推进
已完成 #07 离线证据/驱动/权限核对并归档；真正根因仍需异常窗同步物理短按全链路证据，未改设备/源码
下一步 → 等待用户现场安全条件做一次短按同步采集；不做猜测性PMIC/输入修改
关联证据见 D:\capture\TB371FC-20261216-OpenCode\07-powerkey\powerkey-offline-audit.md

### #09 正常关机、闪烁光标与离线充电 UI · 待推进
已补 PNG 6帧格式与 AVB/verity 静态证据；#09 根因未现场分流、CHG02 未刷写，继续待现场安全条件
下一步 → 需要有人值守真机分层验证与正式Soong路径；不直接刷CHG02/CHG01
关联证据见 D:\capture\TB371FC-20261216-OpenCode\09-charger\gemini-followup-png-avb.md

### #10 充电兼容、错误限流与 PPS 保护 · 待推进
Gemini 确认锁存小修闭合，#10 v2 隔离候选就绪但仍未上机未启用，泵保持禁用
下一步 → 等待专项授权/电芯热保护实测；维持 enable=0
关联证据见 D:\capture\TB371FC-20261216-OpenCode\Gemini-Crosscheck-1216\gemini-v3-latch-response-20261216.md

### #08 无线网络间歇失联与自动找回 · 待推进
已完成 #08 四子项离线证据与缺口核对；未改代码/配置/设备，无新的可独立实施改动
下一步 → 保留已有成果，待现场自然异常/深睡与全新默认验证；不与 #01/带坞/LPM 混测
关联证据见 D:\capture\TB371FC-20261216-OpenCode\08-wifi\wifi-offline-audit.md

### #11 最近任务中部横滑晚呈现 · 受阻
离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked
下一步 → 需现场或专项授权；保持隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\11-17-ui-graphics\ui-graphics-offline-audit.md

### #12 最近任务左右到头回弹无法接管 · 受阻
离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked
下一步 → 需现场或专项授权；保持隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\11-17-ui-graphics\ui-graphics-offline-audit.md

### #13 应用启动动画顿挫和疑似位置跳变 · 受阻
离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked
下一步 → 需现场或专项授权；保持隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\11-17-ui-graphics\ui-graphics-offline-audit.md

### #14 游戏和大型应用持续性能 · 受阻
离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked
下一步 → 需现场或专项授权；保持隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\11-17-ui-graphics\ui-graphics-offline-audit.md

### #15 显示侧 SMMU 成组错误 · 受阻
离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked
下一步 → 需现场或专项授权；保持隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\11-17-ui-graphics\ui-graphics-offline-audit.md

### #16 高刷设置入口和应用切换策略 · 受阻
离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked
下一步 → 需现场或专项授权；保持隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\11-17-ui-graphics\ui-graphics-offline-audit.md

### #17 OpenGL ES 与 Vulkan 能力边界 · 受阻
离线核对完成，缺真机/现场/专项 trace 或应用授权，标记 blocked
下一步 → 需现场或专项授权；保持隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\11-17-ui-graphics\ui-graphics-offline-audit.md

### #18 内存与休眠调度 · 待推进
已完成 #18 离线配置/init/fstab/内核证据核对；运行时压力与s2idle验收缺失，未操作设备未改配置
下一步 → 等待设备在线只读快照与安全内存压力/真机睡眠条件；不无目标调参
关联证据见 D:\capture\TB371FC-20261216-OpenCode\18-memory\memory-suspend-audit.md

### #20 Venus 首次固件 fatal 与恢复 · 待推进
已完成离线证据/配置核对；未改源码/配置/设备，剩余需安全素材/现场或授权
下一步 → 等待合法测试素材与现场/专项授权；不做无证据XML/属性/DRM改动
关联证据见 D:\capture\TB371FC-20261216-OpenCode\19-24-media\media-hdr-offline-audit.md

### #19 HEVC 硬编码没有进入正式服务 · 待推进
已完成离线证据/配置核对；未改源码/配置/设备，剩余需安全素材/现场或授权
下一步 → 等待合法测试素材与现场/专项授权；不做无证据XML/属性/DRM改动
关联证据见 D:\capture\TB371FC-20261216-OpenCode\19-24-media\media-hdr-offline-audit.md

### #21 4K 高帧率真实播放上限 · 待推进
已完成离线证据/配置核对；未改源码/配置/设备，剩余需安全素材/现场或授权
下一步 → 等待合法测试素材与现场/专项授权；不做无证据XML/属性/DRM改动
关联证据见 D:\capture\TB371FC-20261216-OpenCode\19-24-media\media-hdr-offline-audit.md

### #22 第三方播放器和跑分视频卡顿 · 待推进
已完成离线证据/配置核对；未改源码/配置/设备，剩余需安全素材/现场或授权
下一步 → 等待合法测试素材与现场/专项授权；不做无证据XML/属性/DRM改动
关联证据见 D:\capture\TB371FC-20261216-OpenCode\19-24-media\media-hdr-offline-audit.md

### #23 内屏仍为 SDR · 待推进
已完成离线证据/配置核对；未改源码/配置/设备，剩余需安全素材/现场或授权
下一步 → 等待合法测试素材与现场/专项授权；不做无证据XML/属性/DRM改动
关联证据见 D:\capture\TB371FC-20261216-OpenCode\19-24-media\media-hdr-offline-audit.md

### #24 HDR10+ 和加密内容 · 待推进
已完成离线证据/配置核对；未改源码/配置/设备，剩余需安全素材/现场或授权
下一步 → 等待合法测试素材与现场/专项授权；不做无证据XML/属性/DRM改动
关联证据见 D:\capture\TB371FC-20261216-OpenCode\19-24-media\media-hdr-offline-audit.md

### #25 前后摄完整体验 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #26 闪光灯模块类型读取失败 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #27 A17 人脸识别 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #28 USB-C 音频 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #29 蓝牙 A2DP、HID 与长稳 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #30 microSD、exFAT 和恢复 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #31 手写笔 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #32 POGO 键盘 · 已验
KB01 键盘打字和触控板恢复，提交 224daabf4
下一步 → 仅防回归，合盖见 HALL

### #33 直连电脑仍未协商 SuperSpeed · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #34 MTP 与 PTP 的实际文件交换 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #35 USB 网络共享 · 受阻
离线核对完成，缺硬件/现场/隐私授权证据，按规则标记 blocked
下一步 → 需现场/专项授权；保持当前产品配置与隔离候选不刷写
关联证据见 D:\capture\TB371FC-20261216-OpenCode\25-36-peripherals\peripherals-offline-audit.md

### #37 当前内核、模块和镜像运行时配套 · 待推进
已完成 #37 离线证据/缺口审计；当前镜像主要路径有记录，完整同启动模块与运行时配套快照缺失，未操作设备未改代码
下一步 → 等待设备在线只读同启动全量快照；保持当前已验镜像，不凭历史窗口拼接通过
关联证据见 D:\capture\TB371FC-20261216-OpenCode\37-runtime\runtime-support-audit.md

### #39 未裁定的内核配置和模块 · 待推进
已完成 #39 高价值 Kconfig 离线核对与依赖/风险边界；未改配置/未编译/未上机，当前无安全和可独立推进的开启目标
下一步 → 保持当前配置；待具体消费者/现场证据与专项授权
关联证据见 D:\capture\TB371FC-20261216-OpenCode\39-kconfig\kconfig-offline-audit.md

### #40 Vendor 原生服务与旧路径残留 · 待推进
已完成 #40 离线源码/镜像/既有运行态核对与残留边界；关键缺口为完整 lshal/maps/VINTF 只读快照，未操作设备未改代码
下一步 → 保留现有原生 HAL 路径与私有依赖；待授权只读快照后再评估清理
关联证据见 D:\capture\TB371FC-20261216-OpenCode\40-runtime\vendor-runtime-audit.md

### #41 4 KiB 在机与 16 KiB 兼容边界 · 待推进
已完成 #41 4KiB/16KiB边界离线核对；当前继续保持4KiB，16KiB前置证据缺失且属专项，不改动设备或构建
下一步 → 等待专项目标与隔离环境再做全量对齐审计
关联证据见 D:\capture\TB371FC-20261216-OpenCode\41-pagesize\pagesize-audit.md

### #44 长期稳定性与待机 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #38 同源全量构建 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #42 SELinux 正式收口 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #45 A/B 更新、成功标记与回滚 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #46 跨开发者复刻 · 受阻
离线证据与缺口已核对，缺专项授权/独立构建/长时现场条件，标记 blocked
下一步 → 保持当前基线；待专项计划与安全条件后再单变量推进
关联证据见 D:\capture\TB371FC-20261216-OpenCode\38-46-release\release-readiness-offline-audit.md

### #48 启动约1.5小时后 F2FS CP Error 导致 /data 写入 EIO 与 Zygote 崩溃循环（停在启动动画） · 执行中 · Codex-1217-A 接班号 241 · build,device,repo · 源码基线已变
FS48已过离线预检；验证旧版首次接入无线开关0未开启，主机监听修复7项测试通过，现PID60816。DS cf2c90a012366095504270d19f145e00输出超限，隔离小测试e46efb7438af319a8b3f77ac41d5db41已验。备份PID64188持续，未写入。归档远端1ce3fe9f0，Release images-20261216 9/9哈希一致。
下一步 → 等到VERIFIED且同机、回退条件成立，按FS48.md执行；复核原生检查、SSA及长稳
关联证据见 D:\capture\TB371FC-20261217-FS48\FS48.md
**在途勿重发** {"id": "fs48-1217-backup01", "kind": "test", "started": "2026-12-17T01:41:45+08:00", "plan": "机主授权备份后原生fsck。只读加密userdata 112170184704字节，备份隔离至D盘非同步本地，禁止云传。并行准备fstab check及同步修复，离线DeepSeek 2dfb02dd395e2b395f75a9d2192d0b8a", "base": "da1c0a45b909a6c8bc120bff48ffeab62432b09ae513a0f50be302a554e39593"}

