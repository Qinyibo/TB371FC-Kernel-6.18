# 流畅度 · 当前实测和两个独立候选

**没有在平板上改变任何刷新率、调度、动画、温控或电源设置。** 本轮只读留存记录，缺少解锁后的同温度、同内容 A/B，不宣布流畅度或功耗改善。下列两项需分开验证。

## 留存帧记录

同一开机采样两次，约间隔 10 分钟。原始帧行完全相同，仅算一次。抓取时设备已息屏。三者均报告 20.83 ms 的帧间隔，折合约 48 Hz，这是调度间隔，不是实际画面呈现率。各窗口时间段不同，不宜据此比较应用优劣。没有重置统计。

| 进程 | 留存行 / 有效行 | 有效行 P50 / P95 / P99，毫秒 | 触及或错过截止 | 进程累计卡顿帧 / 总帧 |
|---|---:|---:|---:|---:|
| SystemUI | 240 / 235 | 10.803 / 28.536 / 59.188 | 41 | 356 / 5,707 |
| 桌面 | 240 / 233 | 3.881 / 9.879 / 14.498 | 4 | 108 / 7,731 |
| 汽水音乐 | 120 / 119 | 6.882 / 9.789 / 13.147 | 3 | 142 / 106,435 |

按 [FrameInfo::duration](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/libs/hwui/FrameInfo.h#170) 计算 FrameCompleted − IntendedVsync，再扣正的 SyncStart − SyncQueued。按最近秩取百分位。单独记录 [JankTracker](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/libs/hwui/JankTracker.cpp#172) 的累计值。明细仅选 flags 为 0 且顺序和时间字段有效的行，用 GpuCompleted ≥ 记录中的 FrameDeadline 计数。此计数不能换算为物理漏显帧。手工统计与平台累计分母不同。设置进程无可用记录。

排除 10 条带标志记录，另排除 3 条 flags 为 0 但完成早于开始的记录，包括 SystemUI 两条和音乐一条。桌面另有一条带跳帧标志的记录也出现旧时间，只排除一次。04:57:32 的 HAL 当前值为 CPU 19.0–21.4 °C、GPU 17.4–17.9 °C、电池 13.9 °C，热状态为 0。这是采集时的息屏读数，不能拿来估算这些历史帧的温升。

## SurfaceFlinger 独立复核

同机的 FrameTimeline 另保留了 64 条显示帧记录。排除 4 条 Display not ON，60 条有效记录中 59 条未标卡顿，1 条为 GPU 合成期间 SurfaceFlinger 错过截止。物理 VSync 周期中位数 6.944448 ms，约 144 Hz。59 个相邻有效呈现间隔里，38 个是 20.83 ms、18 个是 20.84 ms，合计 56 个接近三倍 VSync 周期。其余为 13.89、27.78、62.50 ms 各 1 个。

这是显示合成端记录，与应用报告的 48 Hz 间隔相符。未记录屏幕内容，没有把这段混合留存当作固定负载，也不能把每个间隔解释为同一个应用的帧。实机释放前仍要匹配内容、屏幕状态、输入和温度。

## 候选一，取消不适配 144 Hz 模式组的默认 60 Hz 上限

- 内屏的物理模式为 144、120、60 Hz，分别在不同组。实测默认组为 144，allowGroupSwitching=false，enableFrameRateOverride=true。最低设置 0，峰值 Infinity，低电量模式关闭，三种动画均为 1.0。内置板级资源只设置默认峰值 144，仍继承默认渲染上限 60。DisplayModeDirector 送出的普通区间为 0–60，显式请求区间上限为 144，SF 实报 renderRate=48。
- [DisplayModeDirector](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/services/core/java/com/android/server/display/mode/DisplayModeDirector.java#1246) 设置默认投票。[SurfaceFlinger](https://android.googlesource.com/platform/frameworks/native/+/593e3052380a5890d9c5fcefcda1e7275f6a2c01/services/surfaceflinger/Scheduler/RefreshRateSelector.cpp#1678) 按同组物理模式及整数分频筛选。144 的二分频为 72，超过 60，三分频为 48，正好吻合本次读数。实际选择仍受内容、用户、亮度和热限制等影响。
- 候选在已有 TB371FCFramework 静态 RRO 中只加一个资源引用，让 config_defaultRefreshRate 与原有 config_defaultPeakRefreshRate 共用数值。通过 AOSP 原生资源消除这台设备上的不匹配。不设最低帧率，不切换物理组，不改平台投票优先级。特意使用显式引用，避免依赖 [RefreshRateData](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/services/core/java/com/android/server/display/config/RefreshRateData.java#187) 不再承诺的 0 值回退行为。默认投票可能影响外屏，必须联测。
- 从 SF 固定刷新率路径提取分频和判断代码，9 组对照通过。普通范围候选从 48、36、28.8、24、20.57 增加 72、144，旧低档全部保留。另加 60 上限时最高仍是 48。不承诺实际跑满 144。更高渲染率可能增加负载，实测每帧耗电、温控、长时间帧稳和空闲行为以前不采用。
- 实机静态 RRO 不包含源码树后来增加的长按电源键配置。对照编译按现装资源表保留原行为，manifest、resources.arsc、power_profile.xml 三项均与实机原包逐字节相同。候选两次编译相同，仅 resources.arsc 改变。16-live-table.patch 和 16-board-reference.patch 是同一改动面向两个不同基底，二选一，不能叠加。后者不能直接作为实装镜像基底。APK 均未签名，不可安装。未测试设备 idmap 和实际调度。撤销方式是反向应用对应源码补丁，真机无变化。

## 候选二，防止上一帧计时出现在新帧

- 当前原始记录中，若干 FrameCompleted 小于 SwapBuffersCompleted，GpuCompleted 小于 CommandSubmissionCompleted。正常 [CanvasContext](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/libs/hwui/renderthread/CanvasContext.cpp#1083) 的最终赋值使用 max，完成后不应出现这种关系。
- [RingBuffer](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/libs/hwui/utils/RingBuffer.h) 会复用旧对象。HWUI 接收新 UI 帧时覆盖前 15 项，后 11 项可能仍保留上一轮完成或呈现时间。在这个交接点把渲染侧旧值清为 0，等待当前帧的实际写入。保持 UI 线程字段、跳帧标记重置和正常完成路径。0 必须当作尚未报告。没有修改实际调度或卡顿判据。
- 主机测试从锁定的 AOSP 版本提取实际导入函数与环形容器，省去未调用的平台时钟函数。120 个槽，4 轮回绕或清空，另含 48 次同槽复用，共 528 次刻意预置旧值的导入。原版每次残留旧完成值，补丁版 0 次。两者的 UI 字段和当前帧完成后计算都符合预期。完整的原版和修改版 FrameInfo.cpp 都已用 Android NDK 编成 AArch64 对象，尚未链接或部署整套 libhwui。
- 不能从静态结果判断三条现场异常一定都来自这个路径。异步回调晚到或跨代写回需要另外跟踪，清零不解决所有并发问题。本次保留 hwui_unit_tests 回归用例，尚未在 Android 跑完整测试。没有把离线清理时间戳的效果说成掉帧减少。

## 复测条件

先检查 144 物理模式及实际调度频率，保持相同自动亮度状态、温度区间、供电和负载，固定无私密内容的样例、桌面切换、列表与通知栏路径。按冷暖启动、帧时间、截止、物理呈现、温升和功耗分别验收。单变量 A/B 与回退重测应包含 60/120/144、视频节奏、低电量、锁屏恢复、外接镜像。单次最高值不计为优化。若无可重复收益或存在功耗、热稳定性回退，不采用候选。
