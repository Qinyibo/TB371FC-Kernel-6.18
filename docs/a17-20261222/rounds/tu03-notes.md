# TB371FC · 原生 HDR 链路 · TU03

**当前推荐的 Turnip 候选是 TU03。** 这是本机离线开发包，没有自动安装或刷写逻辑。Pad 仍运行 ROLE03B、PHOTO25、MEDIA32。原生 P010 读取和同色域回读已经实测恢复，物理内屏仍为 AB24、8 bpc、SDR。不能将本包视作已验的 HDR 直出 ROM。

## 核心结果

| 范围 | 实测 |
|---|---|
| 4K HEVC | 原视频探针 10 组，26 次回读均为 8192 个不透明像素，品红残留和亮度倒退均为 0。实装库在测试前后均复现 P010 透明。NV12 对照正常。 |
| GPU 彩色采样 | 同滤波器 63 组、分开配置亮度和色度滤波器 63 组。以亮度像素中心为采样点。每组 4096 像素，1024 个亮度码值全部可区分，UV 次序、BT.709、BT.2020、全幅与限幅、色度位置均复核。最大绝对误差 0.001050。 |
| 原始精度 | 6 个片源均由 c2.v4l2.hevc.decoder 硬解。标称 1000 和 4000 尼特的 PQ、HLG 等在同传递函数下，直接读取 F16 与 RGB10 均为 64/64，最大 RGB10 偏差不到 1 个码值。原先 47 和 58 级来自 sRGB 回读。 |
| 合成端 | 原尺寸视频及单独提交的 RGB10、P010 均实测落到 AB24。系统虚拟显示请求格式 43，实际缓冲为 1。修复分支在独立实机队列测试中把 256 级恢复到 1024 级。原始代码未通过新回归用例，候选的 AOSP CompositionEngine 598 个测试连续两轮全过。 |
| 尚缺条件 | 当前 DRM 主平面无 AB30，色彩管线能力返回 EOPNOTSUPP，CRTC 无 GAMMA_LUT。面板仍缺实测亮度与色域标定。未启用没有依据的 HDR 能力、背光策略或 DSC 参数。 |

## 镜像怎么区分

| 候选 | 相对基底 | 改动 |
|---|---|---|
| vendor-TU03-67f179d5.img | PHOTO25 | 仅 lib64/hw/vulkan.freedreno.so |
| vendor-TU03-HWC01-2098e83b.img | TU03 | 再改 bin/hw/android.hardware.composer.hwc3-service.drm，供后续配合 AB30 验证高精度 SDR 映射 |
| boot-ab30-01.img | ROLE03B | 两个平面表接受线性 ABGR2101010，压缩表不变 |
| boot-gc-01.img | ROLE03B | 双路 DSPP 归属、1024 项 GAMMA_LUT |
| boot-dither-01.img | ROLE03B | 独立的 8 位空间抖动候选 |

三份 boot 彼此独立，不能靠依次写入累加。先验单变量，再做联测。vendor 各级空打包和重复构建逐字节一致，696 个节点只有指定内容变化，权限和 SELinux 标签不变。GAMMA_LUT 与空间抖动只做了构建和内存模拟。SurfaceFlinger 二进制仅用于后续原生系统集成，禁止覆盖只读 MEDIA32。原始 A 槽回退件和镜像的哈希见 manifest.json。写入、回退必须满足项目 BASELINE.md 和本轮明确授权，不自动切槽或重刷。

## 复现

1. 源码基线为本机 Android 17 QPR2 CP4A.261205.010、ACK 6.18.65 和 Mesa 提交 3881e3b53fbc3c8ffe3cc2e595f89014a8dca17d。先确认补丁是否已经应用。每个子目录对应独立 Git 根。
2. build/soong 的位数解析补丁保留产品的 vulkan.freedreno:64。Mesa 先用项目已有的静态 drirc 补丁，再用 0002 稳定 ISA 字段顺序，最后用 0003 修复 P010。未固定顺序时 5 次生成的头文件哈希均不同，改后 4 次构建各额外生成 5 份，20 份均相同。仅固定生成器的对照库仍复现透明，应用 P010 后恢复。未声称历史实装库与重建库逐字节相同。
3. HWC 的 PHOTO25 基线补丁已在原项目使用，干净源码才需要重放。hwc-client-target.patch 与 SurfaceFlinger 补丁各自独立。HWC 请求的是高精度 sRGB 合成，HDR 直出、混合图层与外屏不强制启用。静态用例通过，服务实际协商仍待上机。回退源码在原仓按反序使用 git apply -R。
4. 使用原项目构建环境的单图增量目标，保留 out。不要从调试隔离树打整包。以下分别在 Android 根目录执行，内核构建条件见 kernel/README.md。

~~~sh
(cd build/soong && go test ./android/...)
SOONG_ONLY=true build/soong/bin/build_sdk build '{"targets":["-j4","out/target/product/tb371fc/vendor/lib64/hw/vulkan.freedreno.so"]}'
SOONG_ONLY=true build/soong/bin/build_sdk build '{"targets":["-j4","android.hardware.composer.hwc3-service.drm","surfaceflinger","libcompositionengine_test"]}'
~~~

5. 解包后可先用 sha256sum -c SHA256SUMS。离线复核 GPU 浮点结果用 python3 tests/pixels.py evidence/rgba.bin。普通和分离滤波器两份原始数据的 SHA-256 完全相同，仅保留一份。

## 实机测试

只在同机已核验、无敏感前台、屏幕已解锁且静音、以下两个测试包均不存在的情况下使用。T 为当次 USB transport_id。测试进程通过 Android 的可更新驱动命名空间加载包内候选，不改全局设置。仅本次 instrumentation 允许使用平台内部测试接口。

~~~sh
adb -t "$T" install --user 0 -t tests/video4.apk
adb -t "$T" install --user 0 -t tests/TU03.apk
adb -t "$T" shell am instrument --user 0 --no-hidden-api-checks -e route 7 -e clip 0 -e driver test org.example.tucheck.r6/.DriverRun
adb -t "$T" shell logcat -b main -d --pid="$(adb -t "$T" shell pidof org.example.tbvideo.r5)" -s VideoRoute:I TurnipRun:I vulkan:D -v raw
~~~

确认完成标记后再测下一项。测试号首位是 route，次位是 clip。原品红探针用 03、00、01、02、73、70、71、72、83、81，等待 FINISHED。50–55 为高精度测试，等待 HDR_END。93 为 GPU 向量，等待 COLOR_END。把 driver 设为 builtin 可对照系统库。结束时只卸载本次安装的 org.example.tucheck.r6 和 org.example.tbvideo.r5。

TU03-mixed.apk 采用同一包名，单独配合 video4.apk 做 93。DisplayProbe.apk 是自包含的另一版测试包，必须先卸载同包名的测试版本。它的 route 4 测内屏，6、7 测仅自己的虚拟显示，3 测直接提交，8 测窗口格式选择。直接提交和格式选择用 builtin。只检查自有进程日志。不要用这些结果宣称已替换系统服务。

## 对照资料

[Vulkan 色度重建](https://docs.vulkan.org/spec/latest/chapters/textures.html) 与 [逐平面传输](https://docs.vulkan.org/spec/latest/chapters/copies.html) 用于核对采样和复制。GC 参照 [Linux DRM 色彩管理](https://docs.kernel.org/gpu/drm-kms.html) 和 [上游 DSPP GC](https://www.mail-archive.com/dri-devel%40lists.freedesktop.org/msg570586.html)。实机数据、源码差异、构建哈希、失败对照和复测均在本包 evidence 与项目现场。
