# TB371FC · HDR 合成与显示候选 R6

**实机仍在输出 SDR。** 新 Turnip 仅加载到自有探针，SurfaceFlinger、HWC 与内核候选均未替换实装。测试后精确回读 ROLE03B、PHOTO25、MEDIA32，三者不变。

## 实测断点

| 环节 | 结果 |
|---|---|
| 4K HEVC Main10 | 原 PQ、HLG 和新增标称 1000、4000 尼特 PQ、完整 HLG 均硬解。保留传递函数时，F16 和 RGB10 每段 64 级全分开，RGB10 最大误差小于 1 个码值。|
| 合成输出 | 私有显示请求格式 43，ImageReader 也报告 43，但底层 AHardwareBuffer 为 1。与直接请求 8 位的 4 组输出逐项相同。原生窗口实机单测改为保留 43 后，两次均得到 1024 级。|
| 内屏扫描 | 2944×1840 原尺寸视频与直接提交的无缩放图层均为 AB24。8 个平面都没有 AB30。对当前 DRM 文件描述符开启平面色彩管线返回 EOPNOTSUPP。|
| 硬件边界 | 当前实际 DSI 的 display_info.bpc 为 8。原厂同型号面板资料也是 DSC 8 bpc。原厂 HDR 标志、420 尼特参考值不能代替本机标定。当前无有效亮度曲线或 HDR 余量，HWC 未报告 HDR10、HLG 或广色域。|

## 原生改动

- **SF01** 只处理 GPU 虚拟显示初始化时的高精度 RGB10 请求，保留编码器和物理显示的现有策略。Android 实机上原代码在新增回归用例中调用 setBuffersFormat(1) 而失败。改后 79 个测试套件、598 个用例两轮全通过。另有 109 个相关用例连续两轮通过。这是独立测试程序，不是运行中服务的端到端验收。
- **HWC01** 只有内屏主平面具备 AB30、输出为标准 SDR 且 PQ 或 HLG 走全客户端合成时，才请求 10 位 sRGB 目标。混合图层和返回 SDR 时恢复 8 位，避免用 2 位透明度处理混合。13 个分支用例在 Clang 和 GCC 下通过。没有改 HDR 类型、亮度、色域或面板时序。实际切换需在内核支持 AB30 后复测。
- 两个未改版本均与实装逐字节相同。SF01 的 48 个直接依赖和 HWC01 的 17 个直接依赖按实机映射校验，无新增导入或未解析符号。libsync 的 3 个全局导出沿用原服务的 Bionic 版本解析规则。

## 使用边界

本目录没有自动刷写命令。每次只变一个组件，先验证回退。独立 HWC 镜像位于 vendor/，基于 PHOTO25，仅改合成服务。另交付的 vendor-TU02-HWC01-c9162ee5.img 基于 TU02，仅再改合成服务，相对原机共两处变化。两者都通过空打包、重复打包、fsck 和 696 个节点比对。用 vendor/manifest.json 查找精确哈希及上一级基底。两种镜像均未上机。

- 只在获得新授权并满足项目 BASELINE.md 时，才可用同机 TWRP 操作 vendor_a。原始回退件在项目 native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img。
- 10 位物理合成先验单独 AB30 内核，再验证 HWC。对照 SDR → PQ → HLG → SDR，读 DRM 实际格式、颜色、亮度、144 Hz、休眠唤醒和外接显示。GC 和抖动候选各自独立，不能依次覆盖当成合并版。
- binaries/surfaceflinger 供对照和未来系统集成。MEDIA32 保持只读，禁止拷贝覆盖、挂载替换、停止当前服务或以本包刷 system_a。

## 构建和复测

在同版 Android 17 QPR2 树中，SF 补丁相对 frameworks/native。HWC 补丁相对 external/drm_hwcomposer。原项目已有 hwc-photo25-base.patch 时不要重复应用。对干净树先用该补丁还原 PHOTO25 行为，再应用 hwc-client-target.patch。按相反顺序反向应用即可撤回。实机选中的 cpuset 和 init、VINTF 保持原样。

~~~sh
SOONG_ONLY=true build/soong/bin/build_sdk build '{"targets":["-j4","surfaceflinger","libcompositionengine_test","android.hardware.composer.hwc3-service.drm"]}'
~~~

在授权的 userdebug 实验机上，tests/CompositionEngine/libcompositionengine_test 可用普通 shell 单独运行。只执行 RenderSurface 相关用例时加 --gtest_filter=RenderSurfaceTest.*。tests/DisplayProbe.apk 是独立无权限自测，限空闲、静音且无同包名应用时运行。不要与 Turnip 测试包同时安装。下面的 T 是已经核验的当前 USB transport_id。

~~~sh
adb -t "$T" install --user 0 -t tests/DisplayProbe.apk
adb -t "$T" shell am instrument --user 0 --no-hidden-api-checks -e route 4 -e clip 3 -e driver test org.example.tucheck.r6/.DriverRun
adb -t "$T" shell logcat -b main -d --pid="$(adb -t "$T" shell pidof org.example.tucheck.r6)" -s TurnipRun:I -v raw
adb -t "$T" uninstall org.example.tucheck.r6
~~~

等待 HDR_END 后再结束本轮。测试选项只用于自有进程选择候选驱动，不改系统策略。route 4 测内屏视频，6、7 测自有内容的私有显示，clip 0、3、4、5 分别为 SDR、PQ 1000、HLG、PQ 4000，6–9 为内屏原尺寸片。route 8、clip 0、driver builtin 测原生队列。route 3、clip 0–7、driver builtin 测自有图层直接提交。原始测试失败和复测分别保留在项目现场。

## 来源

[Linux DRM 色彩管线说明](https://docs.kernel.org/gpu/rfc/color_pipeline.html) 对应平面颜色操作的能力边界。[DRM KMS 色彩管理](https://docs.kernel.org/gpu/drm-kms.html) 说明了 CRTC 伽马与颜色矩阵。[Vulkan 采样规范](https://docs.vulkan.org/spec/latest/chapters/textures.html) 用于核对多平面归一化、色度重建与转换。实测值取自包内 evidence。
