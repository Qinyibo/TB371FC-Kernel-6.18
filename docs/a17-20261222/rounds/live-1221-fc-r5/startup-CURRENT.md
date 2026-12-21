# 汽水音乐现场记录

2026-12-21 03:02 +08:00，Codex-1221-fc-r5。未占用其他任务卡。新冷启动 0 次，未解锁、未唤醒、未点按、未改设置或第三方应用。自动验收还不能开始。屏幕关闭、Keyguard showing 和 inputRestricted 均为 true，媒体音量 1。条件为机主自行解锁、横屏、无其他显示器、静音无播放，桌面或目标应用在前台。只在条件成立后逐轮测，无需机主运行命令。

- ../baseline.json 为双路同机、三分区及本地回退核对。
- resident-1797792793.json 是当前同次启动已停止在后台的旧实例，1 个 Activity、940 个视图、首页已存在、容器下 880 个子孙视图、无焦点。此前已有多次重建。它既不是冷启，也不能从累计帧统计推断修复收益。更早 resident-1797792776.json 采集器未处理 ACTIVITY 前导空格，activityCount 无效，不用于验收。
- static.json 是经过版本哈希约束的发布包静态检查 17/17。原始清单 0x07b0，PackageManager 输出 0x47fb，AOSP ParsedActivityUtils 增补配置位。两者均不包含 0x0800。com.android.window.flags.consolidate_size_config_changes 默认关闭，527717849 自 targetSdk 38 起，禁止开启或作单包替代。
- 强线索为导航器即使没有页面亦能保存空栈信息。有保存状态时预导航分支假定已恢复 Fragment。另一分支在导航器状态非空时跳过默认起点。仍有独立的迟到导航、清空 Bundle 及其他调度路径，旧进程日志未命中跳过标记，不能断言故障当次一定走这些分支。不得修改 APK，不应拦截合法配置变更。
- 离线检查 StartDestination 的 128 个布尔组合通过。audit-apks.json 是两个新 AndroidX 对照包的本地验证，未安装。普通、仅有元数据、重查目的地三组实验只用于诊断。
- DeepSeek 只读设计任务 d989ca23fcbd44055695b3dc31e5b0b5 已成功。仅通用 API 问题，无文件或日志。采用 saved state、ViewModel、焦点和窗口指标，弃用把 isFinishing、singleTop 视为重建判据的建议。
- 下一步在条件满足时复现两轮，记录冷启前后 PID、COLD、方向、配置、焦点、容器和首帧，先不干预。无授权不改系统。随后按门槛验证底栏、后台恢复、竖启、同类应用与样例。

## 06:16 复核

- 最新只读现场证据为 physical-display-1797804286.json、resident-1797804288.json、lifecycle-1797803911.json 与 aligned-1797804805.json。原 resident-1797792793 的 wm 摘要因过滤参数位置混入两项非目标窗口尺寸。更正为 dumpsys activity -p 包名 activities 后复采，目标仍为 sw521dp、请求 PORTRAIT、FIXED_ORIENTATION 留边。114 条生命周期事件与页面统计保持一致。早一份 physical-display-1797804263.json 同因停用。
- 同一进程三条旧记录，真实显示器旋转为 0、1、1。仅第一条有进程启动且发生在竖屏。后两条方向请求后 4.115 和 7.328 ms 服务端已写 d80 的重建事件，离应用首次 onCreate 结束还有 31.845 与 26.232 ms。第三条启动时间报告甚至早于新实例 onCreate 结束。后续 6 次实际旋转与 d00 的重建间隔 11 至 17 ms。没有用旧实例给冷启计分。
- 发布包补充 route-order.json 22 项控制流顺序检查全部命中。无图时 saveState 直接返回空，不能套用已存导航器元数据的假设。另有主线程排队装图、许可同步通知先行的条件路径，无图的观察者会直接退出。真实启用开关、线程、图缓存、补发、热修复、其他业务路由均未证实。
- Google Maven 20 份公开版本源码摘要见 public-router-check.json。独立 API 37 主机对照首批 30 项和新增的 44 项均通过。OrderAudit-API37.zip 含实际构建的两款无权限样例及同源测试。boundary-results.json 为另做的 5 类反例核验，重放旧请求也可能误开首页，不能把补跳逻辑当生产解。DeepSeek 只读 c91d0947ca762aa38ea7e3a621d065a4 已完成，无文件传出。独立用 javap 发现其建议的 getVersion() 不是公共 API，未用。
- 现场入口以 current-tools 为准。冷启动和底栏分开，先验版本哈希、同机同次开机、用户已解锁且静音、无播放、无外屏、合规前台。只有观察到独立冷启动、旧进程退出、新 PID、COLD、真实业务容器、非隐藏页面和稳定焦点，且窗口旋转历史没有改变才允许操作底栏。25 个错误启动与 5 个危险目标的合成记录均已拒绝。这些检查不代表实机已通过。
