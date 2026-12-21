# TB371FC #47 · 通知栏下拉修正候选

**当前状态**　基于实装反汇编与 Android 17 QPR2 公开源的 SystemUI 源码候选。已在 Windows 逐个验证补丁应用和反向还原，并用真实 Compose 运行时运行提取的关键代码。未整编 SystemUI、未签名、未改平板，不能当成已装机修复。现有系统仍可能复发。

## 现场与判断

先读 SystemUI-47-DEX.md。该文件含实装 APK 与 DEX 散列、指令偏移、测试时间与公开源码链接。真实故障时同一个 downTime 的动作到达 SceneContainer，未观测到面板转场。不能仅从 Boolean 返回值证明内层拖动已经接管。原生展开再收起能暂时恢复，禁止拿它做自动化补救。

在单个成功日志里，idle 进入和退出键已经不配对。原 onDispose 重新读取可变场景，实际退出时键可能已经变化。另一个独立风险是上游 initialized 与交给布局的动作位于不同容器，且动作收集器退出时会无条件写空。以上均为风险路径，不证明故障当次有覆盖。一次重复 DOWN 警告无法单独解释后续多次完整手势不转场。

## 两个独立补丁，禁止叠加

- `diagnostics-only.patch` 只用于同源调试版。保留原逻辑，另记录收集器启动、发布、清理、布局读取、过滤前后数量、禁用标志、就绪回调、作用域进出键、指针编号和时间。日志标签 Shade47Trace，仅调试构建。标识是进程内 identityHashCode，不能跨重启关联，也不能宣称它绝无碰撞。布局读取与实际帧提交是不同观测点，须与场景及输入事件交叉校验。日志本身可能改变调度，不能将不复发当成修好。
- `0001-SystemUI-scope-shade-actions.patch` 为修复候选。将唯一可操作内容的动作结果绑定到该次 Compose 作用域。切换内容或原有收集键发生变化时新建独立结果槽，旧清理只能清自己的槽。null 表示尚未交付或已撤销，空映射表示策略有效但没有可用动作。对 Gone 先等生产端完成初始化，再收集过滤结果。布局与就绪判断使用同一快照，退出时捕获与进入相同的场景键。保留原有输入过滤、禁止下拉策略与双指逻辑。没有定时轮询、延时、包名特判、设备特判或强制展开。

基准为 frameworks/base 的 [008444ab4b0b846a884dcbe6de97d8d5cd4e7451](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/)。两个补丁都应从未改动的基准分别评估。文件哈希见 inputs.sha256。

## 验证与边界

- 从原版与候选提取就绪门槛、DisposableEffect、LaunchedEffect 及清理、场景读取和激活块，分别编译。真实 Compose Runtime 负责重组、协程取消和提交。显示、Android 服务、导航和输入源用宿主替身。模拟器中的帧数不是设备耗时。
- 64 组配对组合覆盖单面板或分栏动作、策略启用或合法禁用、离开场景或覆盖层返回、空闲前 0 至 3 帧、普通取消或注入延后清理。32 个无注入用例里，原逻辑 4 个用例出现就绪而动作未到，候选为 0。32 个注入用例里，原逻辑 16 个出现旧清理清掉新动作，这一顺序只在实验中人为制造。32 个原版用例发生退出键错配，和前两组计数有重叠。不能将次数换算成真实故障概率。
- 候选还通过 6 组延后初始化和合法空源输入测试。12 组输入过滤测试使用实装对应的公开 Kotlin 判定函数和模拟 MotionEvent，用来描述现有行为。Y 为通过、N 为过滤；测试符合旧行为不代表旧行为合理，也没有改写输入规则。
- `verified.txt` 是完整回放摘要。一次早期候选遗漏退出键绑定，提取实码块后暴露失败，已在最终候选修正。
- 仍需真实设备核查同一 collector 从启动到布局提交之间的顺序。若当前收集器主动发布空集，先检查策略禁用和动作源。若发布非空、布局已使用非空且仍无转场，应转查拖动识别和指针交接，不要宣称此候选已经解决。正常回归至少包含左右顶边、桌面下拉、快速上滑、双指、鼠标/触控板和手写笔、息屏恢复、锁屏合法禁用、外屏镜像授权前后、方向切换和异常退出。

## 主机复跑

需要 Python 3、Git、JDK 21、Gradle 8.7 的 lib 目录及同源 frameworks/base。设置 TEST_JAVA 指向 java 可执行文件，KOTLIN_LIB 指向 Gradle 8.7/lib。把以下依赖的 JAR 放到本目录的 lib 子目录，文件名及哈希必须与 inputs.sha256 一致。为保持来源可核验，未附第三方预编译二进制或完整 Android 系统 APK。

- org.jetbrains.compose.runtime:runtime-desktop:1.6.0
- org.jetbrains.compose.compiler:compiler:1.5.8.1
- org.jetbrains.kotlinx:kotlinx-coroutines-core-jvm:1.7.3
- org.jetbrains.kotlinx:atomicfu-jvm:0.23.2
- androidx.collection:collection-jvm:1.5.0

运行 `python -B replay47.py /path/to/frameworks/base`。它只在临时目录中打补丁并反向还原，不写原始源码。任何完整源码编译或设备部署都另行按系统门禁办理。
