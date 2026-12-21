# #47 · 实机 SystemUI 反汇编复核

TB371FC，Android 17 QPR2，CP4A.261205.010，MEDIA32，ROLE03B。下列是 Android SDK 35 dexdump 提取的实机指令。第一列为 classes.dex 十六进制偏移，第二列为方法内指令偏移。省略不相关指令和索引注释，缩写部分包前缀。不同方法的寄存器不能按编号直接关联。

- SystemUI.apk SHA-256 为 8386c603f1404182af1b4259b24433d3c550e548fa97dba77d0d0093e1abc29e
- classes.dex SHA-256 为 90161c58adba3668bb9e54ebbc5b53119c8dd8646932297e6fc7df2d208e686e
- 机上开启 SceneContainer、转发现代化、重复流过滤、黑屏启动修正。未更改这些开关。

## 请 Gemini 优先检查

1. 请区分“旧收集器先清空，下一次组合过早确认 ready”与“旧收集器晚于新收集器覆盖非空值”。后者需要独立的调度证据。
2. 失败时没有观测到转场更新。请检查外层按下、内层拖动接管、动作映射、Compose 提交与窗口隐藏的先后，不设 2 ms 截止时间。
3. 策略合法禁用下拉时过滤结果允许为空，不能用非空作为所有场景的就绪条件，也不能保留失效的旧动作。请给出反例与最小验证方法。

## 1 · 动作收集与退出清理

实际收集器为 InternalSceneContainer$7$1。正常返回和异常退出均对映射和内容键写 EmptyMap。异常分支清理后重新抛出。异常表将 0011–0014、0022–0076、0085–009b 的异常导向 0015，随后跳 009b。未看到写入前的所有者检查。静态指令不说明实际调度次序，也不说明当时内容键是不是 Gone。

~~~text
SceneContainerKt$InternalSceneContainer$7$1.invokeSuspend
d03560  +0014   goto 0079
d03562  +0015   move-exception v13
d03564  +0016   goto/16 009b
d03574  +001e   return-object v3
d03580  +0024   iget-object v2, v12, LInternal$7$1;.$actionableContentKey:Lstl/ContentKey;
d03598  +0030   iget-object v2, v12, LInternal$7$1;.$actionableContentKey:Lstl/ContentKey;
d035a4  +0036   iget-object v2, v12, LInternal$7$1;.$actionableContentKey:Lstl/ContentKey;
d035b4  +003e   invoke-interface {v13}, Lscene/ui/composable/ActionableContent;.getUserActions:()Lkotlinx/coroutines/flow/Flow;
d035bc  +0042   invoke-virtual {v0, v13}, Lscene/ui/viewmodel/SceneContainerViewModel;.filteredUserActions:(Lkotlinx/coroutines/flow/Flow;)Lkotlinx/coroutines/flow/FlowKt__ZipKt$combine$$inlined$unsafeFlow$1;
d035c8  +0048   iget-object v2, v12, LInternal$7$1;.$userActionsByContentKey:Ljava/util/Map;
d035cc  +004a   iget-object v5, v12, LInternal$7$1;.$actionableContentKey:Lstl/ContentKey;
d035ee  +005b   iput-object v2, v0, LInternal$7$1$1;.$userActionsByContentKey:Ljava/util/Map;
d035f2  +005d   iput-object v5, v0, LInternal$7$1$1;.$actionableContentKey:Lstl/ContentKey;
d0361c  +0072   invoke-virtual {v13, v0, v12}, Lkotlinx/coroutines/flow/FlowKt__ZipKt$combine$$inlined$unsafeFlow$1;.collect:(Lkotlinx/coroutines/flow/FlowCollector;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
d03628  +0078   return-object v1
d0362a  +0079   iget-object v13, v12, LInternal$7$1;.$userActionsByContentKey:Ljava/util/Map;
d0362e  +007b   iget-object v12, v12, LInternal$7$1;.$actionableContentKey:Lstl/ContentKey;
d03632  +007d   sget-object v0, Lkotlin/collections/EmptyMap;.INSTANCE:Lkotlin/collections/EmptyMap;
d03636  +007f   invoke-interface {v13, v12, v0}, Ljava/util/Map;.put:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
d03640  +0084   return-object v12
d0366e  +009b   iget-object v0, v12, LInternal$7$1;.$userActionsByContentKey:Ljava/util/Map;
d03672  +009d   iget-object v12, v12, LInternal$7$1;.$actionableContentKey:Lstl/ContentKey;
d03676  +009f   sget-object v1, Lkotlin/collections/EmptyMap;.INSTANCE:Lkotlin/collections/EmptyMap;
d0367a  +00a1   invoke-interface {v0, v12, v1}, Ljava/util/Map;.put:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
d03680  +00a4   throw v13
~~~

## 2 · 两条收集路径

动作收集器在 emit 写入映射。渲染时没有对应键就返回默认空映射。另一个收集器以 SceneKey 为键写 Boolean，信息源为 userActionsInitialized。

~~~text
SceneContainerKt$InternalSceneContainer$7$1$1.emit
d0339c  +0002   iget-object v0, v11, LInternal$7$1$1;.$userActionsByContentKey:Ljava/util/Map;
d033a0  +0004   iget-object v1, v11, LInternal$7$1$1;.$actionableContentKey:Lstl/ContentKey;
d033fc  +0032   invoke-interface {v5}, Ljava/util/Map$Entry;.getValue:()Ljava/lang/Object;
d03438  +0050   invoke-interface {v7}, Lkotlinx/coroutines/flow/StateFlow;.getValue:()Ljava/lang/Object;
d03480  +0074   invoke-interface {v2, v6, v5}, Ljava/util/Map;.put:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
d03488  +0078   invoke-interface {v0, v1, v2}, Ljava/util/Map;.put:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
~~~
~~~text
SceneContainerKt$$ExternalSyntheticLambda6.invoke
d03012  +0033   sget-object v6, Lkotlin/collections/EmptyMap;.INSTANCE:Lkotlin/collections/EmptyMap;
d03016  +0035   invoke-interface {v3, v5, v6}, Ljava/util/Map;.getOrDefault:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
d030a4  +007c   sget-object v2, Lkotlin/collections/EmptyMap;.INSTANCE:Lkotlin/collections/EmptyMap;
d030a8  +007e   invoke-interface {v3, v12, v2}, Ljava/util/Map;.getOrDefault:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
~~~
~~~text
SceneContainerKt$InternalSceneContainer$9$2$1$1$1$2$1$1.emit
d03930  +0000   check-cast v1, Ljava/lang/Boolean;
d03934  +0002   invoke-virtual {v1}, Ljava/lang/Boolean;.booleanValue:()Z
d0393a  +0005   iget-object v2, v0, LInternal$9$2$1$1$1$2$1$1;.$userActionsInitializedByContentKey:Ljava/util/Map;
d0393e  +0007   iget-object v0, v0, LInternal$9$2$1$1$1$2$1$1;.$sceneKey:Lstl/SceneKey;
d03942  +0009   invoke-interface {v2, v0, v1}, Ljava/util/Map;.put:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
d03948  +000c   sget-object v0, Lkotlin/Unit;.INSTANCE:Lkotlin/Unit;
d0394c  +000e   return-object v0
~~~
~~~text
SceneContainerKt$InternalSceneContainer$9$2$1$1$1$2$1.invokeSuspend
d039c8  +001a   invoke-interface {v7}, Lscene/ui/composable/Scene;.getUserActionsInitialized:()Lkotlinx/coroutines/flow/ReadonlyStateFlow;
d039d4  +0020   iget-object v4, v6, LInternal$9$2$1$1$1$2$1;.$userActionsInitializedByContentKey:Ljava/util/Map;
d039d8  +0022   iget-object v5, v6, LInternal$9$2$1$1$1$2$1;.$sceneKey:Lstl/SceneKey;
d039e2  +0027   iput-object v4, v1, LInternal$9$2$1$1$1$2$1$1;.$userActionsInitializedByContentKey:Ljava/util/Map;
d039e6  +0029   iput-object v5, v1, LInternal$9$2$1$1$1$2$1$1;.$sceneKey:Lstl/SceneKey;
d039f8  +0032   invoke-interface {v7, v1, v6}, Lkotlinx/coroutines/flow/Flow;.collect:(Lkotlinx/coroutines/flow/FlowCollector;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;
~~~

## 3 · 两个状态容器与 idle 门槛

该段新建两个 SnapshotStateMap，随后按 currentScene 对布尔映射做 getOrDefault(false)。idle 判断附近没有检查经过策略过滤和场景解析后交给布局的实际动作集合。DisposableEffect 对应回调报告 IdleSceneEnteredComposition。

~~~text
SceneContainerKt.InternalSceneContainer-ajgufuY
d04456  +041b   new-instance v1, Landroidx/compose/runtime/snapshots/SnapshotStateMap;
d04466  +0423   check-cast v1, Landroidx/compose/runtime/snapshots/SnapshotStateMap;
d0447e  +042f   new-instance v8, Landroidx/compose/runtime/snapshots/SnapshotStateMap;
d0448e  +0437   check-cast v8, Landroidx/compose/runtime/snapshots/SnapshotStateMap;
d04492  +0439   invoke-static {}, Lcom/android/systemui/Flags;.blackScreenOnSceneContainerStartFix:()Z
d0449a  +043d   if-eqz v9, 049c
d044a6  +0443   invoke-interface {v9, v15}, Lstl/content/state/TransitionState;.isIdle:(Lstl/ContentKey;)Z
d044ae  +0447   if-eqz v9, 049c
d044ba  +044d   invoke-interface {v9}, Lstl/content/state/TransitionState;.getCurrentScene:()Lstl/SceneKey;
d044c2  +0451   sget-object v10, Ljava/lang/Boolean;.FALSE:Ljava/lang/Boolean;
d044c6  +0453   invoke-interface {v8, v9, v10}, Ljava/util/Map;.getOrDefault:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
d044d2  +0459   invoke-virtual {v9}, Ljava/lang/Boolean;.booleanValue:()Z
d044da  +045d   if-eqz v9, 049c
d044f2  +0469   invoke-interface {v9}, Lstl/content/state/TransitionState;.getCurrentScene:()Lstl/SceneKey;
d0454a  +0495   invoke-static {v9, v11, v13, v10}, Landroidx/compose/runtime/EffectsKt;.DisposableEffect:(Ljava/lang/Object;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V
~~~
~~~text
SceneContainerKt$$ExternalSyntheticLambda15.invoke
d02956  +000f   invoke-interface {v4}, Lstl/content/state/TransitionState;.getCurrentScene:()Lstl/SceneKey;
d0296c  +001a   new-instance v2, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneEnteredComposition;
d02976  +001f   iput-object v4, v2, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneEnteredComposition;.scene:Lstl/SceneKey;
d02980  +0024   invoke-virtual {v1, v2}, Lscene/domain/interactor/LegacySceneInteractorImpl;.handleEvent:(Lscene/domain/interactor/SceneInteractor$Event;)V
~~~

## 4 · 新线索：退出事件使用的是哪一个场景？

进入回调在 d02994 把可变的 state 捕获到 onDispose。退出时 d03bd4、d03bdc 重新读取 transitionState 和 currentScene，d03bf2 至 d03c06 将读取结果作为退出事件的 scene。事件处理先取已记录的 composedIdleScene，再比较事件的场景；键不等时跳过清理。

实测快照中 06:23:58.687 报告进入 shade 的 idle composition，06:23:58.799 开始向 gone 转场，06:23:58.817 记录退出的键却是 gone。该次下一次展开仍能成功，说明这个错配不是单独触发持续故障的充分条件。应再核对快切场景中尚未被新值覆盖的旧就绪键。

~~~text
SceneContainerKt$$ExternalSyntheticLambda15.invoke
d02986  +0027   new-instance v4, LInternal_ajgufuY$lambda$28$lambda$27$$inlined$onDispose$1;
d02990  +002c   iput-object v0, v4, LInternal_ajgufuY$lambda$28$lambda$27$$inlined$onDispose$1;.$viewModel$inlined:Lscene/ui/viewmodel/SceneContainerViewModel;
d02994  +002e   iput-object v3, v4, LInternal_ajgufuY$lambda$28$lambda$27$$inlined$onDispose$1;.$state$inlined:Lstl/MutableSceneTransitionLayoutStateImpl;
~~~
~~~text
SceneContainerKt$InternalSceneContainer_ajgufuY$lambda$28$lambda$27$$inlined$onDispose$1.dispose
d03bcc  +0000   iget-object v0, v2, LInternal_ajgufuY$lambda$28$lambda$27$$inlined$onDispose$1;.$viewModel$inlined:Lscene/ui/viewmodel/SceneContainerViewModel;
d03bd0  +0002   iget-object v2, v2, LInternal_ajgufuY$lambda$28$lambda$27$$inlined$onDispose$1;.$state$inlined:Lstl/MutableSceneTransitionLayoutStateImpl;
d03bd4  +0004   invoke-virtual {v2}, Lstl/MutableSceneTransitionLayoutStateImpl;.getTransitionState:()Lstl/content/state/TransitionState;
d03bda  +0007   move-result-object v2
d03bdc  +0008   invoke-interface {v2}, Lstl/content/state/TransitionState;.getCurrentScene:()Lstl/SceneKey;
d03be2  +000b   move-result-object v2
d03be4  +000c   iget-object v0, v0, Lscene/ui/viewmodel/SceneContainerViewModel;.sceneInteractor:Lscene/domain/interactor/LegacySceneInteractor;
d03be8  +000e   check-cast v0, Lscene/domain/interactor/LegacySceneInteractorImpl;
d03bec  +0010   invoke-virtual {v0}, Ljava/lang/Object;.getClass:()Ljava/lang/Class;
d03bf2  +0013   new-instance v1, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneExitedComposition;
d03bf6  +0015   invoke-direct {v1}, Ljava/lang/Object;.<init>:()V
d03bfc  +0018   iput-object v2, v1, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneExitedComposition;.scene:Lstl/SceneKey;
d03c00  +001a   invoke-static {}, Ljava/lang/invoke/VarHandle;.storeStoreFence:()V
d03c06  +001d   invoke-virtual {v0, v1}, Lscene/domain/interactor/LegacySceneInteractorImpl;.handleEvent:(Lscene/domain/interactor/SceneInteractor$Event;)V
d03c0c  +0020   return-void
~~~
~~~text
LegacySceneInteractorImpl.handleEvent
ceeec2  +00e7   instance-of v4, v5, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneEnteredComposition;
ceeec6  +00e9   if-eqz v4, 00f5
ceeeca  +00eb   check-cast v5, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneEnteredComposition;
ceeece  +00ed   iget-object v4, v5, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneEnteredComposition;.scene:Lstl/SceneKey;
ceeed2  +00ef   iget-object v5, v1, Lscene/data/repository/SceneContainerRepository;.composedIdleScene$delegate:Landroidx/compose/runtime/MutableState;
ceeed6  +00f1   invoke-interface {v5, v4}, Landroidx/compose/runtime/MutableState;.setValue:(Ljava/lang/Object;)V
ceeedc  +00f4   return-void
ceeede  +00f5   instance-of v4, v5, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneExitedComposition;
ceeee2  +00f7   if-eqz v4, 0111
ceeee6  +00f9   iget-object v4, v1, Lscene/data/repository/SceneContainerRepository;.composedIdleScene$delegate:Landroidx/compose/runtime/MutableState;
ceeeea  +00fb   invoke-interface {v4}, Landroidx/compose/runtime/State;.getValue:()Ljava/lang/Object;
ceeef0  +00fe   move-result-object v4
ceeef2  +00ff   check-cast v4, Lstl/SceneKey;
ceeef6  +0101   check-cast v5, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneExitedComposition;
ceeefa  +0103   iget-object v5, v5, Lscene/domain/interactor/SceneInteractor$Event$IdleSceneExitedComposition;.scene:Lstl/SceneKey;
ceeefe  +0105   invoke-static {v4, v5}, Lkotlin/jvm/internal/Intrinsics;.areEqual:(Ljava/lang/Object;Ljava/lang/Object;)Z
ceef04  +0108   move-result v4
ceef06  +0109   if-eqz v4, 0124
ceef0a  +010b   iget-object v4, v1, Lscene/data/repository/SceneContainerRepository;.composedIdleScene$delegate:Landroidx/compose/runtime/MutableState;
ceef0e  +010d   invoke-interface {v4, v2}, Landroidx/compose/runtime/MutableState;.setValue:(Ljava/lang/Object;)V
ceef14  +0110   return-void
~~~

## 5 · 指针判断

SceneWindowRootView 判定先用 pointerId 和集合。后面的 getDownTime 用于记录，不能据此声称过滤器用 downTime 去重。重复 DOWN 分支可提前返回，无法单独解释后续已进入 SceneContainer 的完整手势为何一直失效。

~~~text
SceneWindowRootView.dispatchTouchEvent
d0db60  +0016   invoke-virtual {v1}, Landroid/view/MotionEvent;.getActionMasked:()I
d0db7c  +0024   invoke-virtual {v1, v2}, Landroid/view/MotionEvent;.getPointerId:(I)I
d0db84  +0028   iget-object v8, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0db9a  +0033   invoke-virtual {v8, v2}, Landroidx/collection/MutableIntSet;.add:(I)Z
d0dba4  +0038   invoke-virtual {v8, v2}, Landroidx/collection/MutableIntSet;.contains:(I)Z
d0dbb0  +003e   iget-object v8, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0dbe8  +005a   iget-object v8, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0dbec  +005c   invoke-virtual {v8}, Landroidx/collection/MutableIntSet;.clear:()V
d0dbf2  +005f   iget-object v8, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0dbf6  +0061   invoke-virtual {v8, v2}, Landroidx/collection/MutableIntSet;.add:(I)Z
d0dc00  +0066   const-string v1, "Dropping duplicate DOWN for pointer "
d0dc5e  +0095   iget-object v10, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0dc62  +0097   invoke-virtual {v1, v9}, Landroid/view/MotionEvent;.getPointerId:(I)I
d0dc6a  +009b   invoke-virtual {v10, v9}, Landroidx/collection/MutableIntSet;.contains:(I)Z
d0dc8c  +00ac   iget-object v2, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0dc98  +00b2   invoke-virtual {v1, v8}, Landroid/view/MotionEvent;.getPointerId:(I)I
d0dca0  +00b6   invoke-virtual {v2, v8}, Landroidx/collection/MutableIntSet;.remove:(I)Z
d0dca8  +00ba   iget-object v2, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0dcb4  +00c0   invoke-virtual {v1, v8}, Landroid/view/MotionEvent;.getPointerId:(I)I
d0dcbc  +00c4   invoke-virtual {v2, v8}, Landroidx/collection/MutableIntSet;.add:(I)Z
d0dcc4  +00c8   iget-object v2, v0, Lscene/ui/view/SceneWindowRootView;.validPointerIds:Landroidx/collection/MutableIntSet;
d0dcc8  +00ca   invoke-virtual {v2}, Landroidx/collection/MutableIntSet;.clear:()V
d0dce6  +00d9   iget-boolean v0, v0, Lscene/ui/view/SceneWindowRootView;.wasLastValidEventHandled:Z
d0dd16  +00f1   invoke-virtual {v1}, Landroid/view/MotionEvent;.getActionMasked:()I
d0dd22  +00f7   invoke-virtual {v1}, Landroid/view/MotionEvent;.getActionMasked:()I
d0de7e  +01a5   invoke-super/range {v18, v19}, Landroid/widget/FrameLayout;.dispatchTouchEvent:(Landroid/view/MotionEvent;)Z
d0de86  +01a9   iput-boolean v2, v0, Lscene/ui/view/SceneWindowRootView;.wasLastValidEventHandled:Z
d0ded8  +01d2   invoke-virtual {v1}, Landroid/view/MotionEvent;.getDownTime:()J
~~~

## 6 · 实测边界

- 竖屏左、右及复发的 downTime 分别为 5216692、5242012、5371641 ms。各自只有单一前台 StatusBar，SceneContainer 的同 downTime 抬手记录为 true，最终仍 gone。没有把相邻快照重复统计为多次独立实验。
- 06:24:23.476 起的一段记录有 12 条输入开始、零条 gone 到 shade 转场更新，5 条 remote input 使窗口可见，包括 06:24:23.477 伴随重复 DOWN 警告的那一次。没有对应 deviceId 和 downTime，不能证明警告与这次转交属于同一输入。
- 正常样本中，输入开始到转场更新日志的间隔可为 0、1 或 2 ms。日志精度和排程不支持把它当作固定故障窗口。
- 同一 SystemUI 进程下，系统主动展开并收起后恢复，且曾再度失效。第二次恢复后，横竖屏左右、桌面路径、真实双指和后续单指通过。另测动画中和稳定后收起两种时机，下一次同手势均成功，未稳定复现。机主全程未接实体键盘，系统报告的逻辑触控板在成功和失败两边都存在。

## 源码定位

- [SceneContainer 的两个状态及 idle](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/packages/SystemUI/compose/features/src/com/android/systemui/scene/ui/composable/SceneContainer.kt#254)
- [动作收集和 finally](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/packages/SystemUI/compose/features/src/com/android/systemui/scene/ui/composable/SceneContainer.kt#322)
- [SceneWindowRootView](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/packages/SystemUI/src/com/android/systemui/scene/ui/view/SceneWindowRootView.kt#101)
- [SceneInteractorImpl 可见性](https://android.googlesource.com/platform/frameworks/base/+/008444ab4b0b846a884dcbe6de97d8d5cd4e7451/packages/SystemUI/src/com/android/systemui/scene/domain/interactor/SceneInteractorImpl.kt#474)

实装的关键路径和公开源码相符。没有运行时动作映射的直接采样，不能把“清空后一直空”当成已确认事实。