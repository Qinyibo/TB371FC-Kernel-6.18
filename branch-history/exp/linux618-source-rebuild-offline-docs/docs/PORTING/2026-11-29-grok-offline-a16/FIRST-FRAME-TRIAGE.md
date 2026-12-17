> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# 首帧分流表 · 下一次真机启动（Allocator 已接入之后）

前提（本表不再验证，只作为分流起点）：`IAllocator/default` 已注册，且 `128×128` / usage `0x300` 与 `2944×1840` / usage `0x1b00` 分配都成功。072 里这两项都曾返回 5（`graphics-targeted.txt` 第 1261、1264–1265 行；文档 38/39「待验收」）。073 已证明内核 `system` 堆分配与 MSM PRIME 导入，不能把那次成功当成 Android 首帧已出。

三种情况必须在**同一次启动**里按 1 → 2 → 3 顺序判断。后面的观察以前面的失败未出现为前提，否则会把根因判错。采集沿用 072 已跑通的 `logcat`：该日志已实际出现 tag `drmhwc`（第 1256、1259、1323–1326 行）和 `RenderEngine`（第 1266 行）。

建议同一次启动只抓这一条日志（情况 1 需要 Verbose，以覆盖平面 FourCC 拒绝；072 默认级别只见到 `I/W/E`，`V` 是否编进并打出标 **待核实**）：

```
logcat -d -s drmhwc:V RenderEngine:F GraphicBufferAllocator:E libc:F
```

再复用 072 终态那种连接器快照（`final-state-before-return.txt` 第 151–154 行已记录 `connected` / `2944x1840` / `enabled` / `128`）。里程碑把该连接器写成 `card0-DSI-1`（`evidence/los23/local-test-072-open-composer-vendor/stage2-milestones.txt` 第 5、7 行）。快照里只有结果、没有写出 sysfs 路径，完整读路径标 **待核实**，不要临时改用未经引用的节点。

---

## 情况 1 · Mapper 已加载，但 FourCC / stride / modifier 不能用于当前显示缓冲

**最有区分度的观察：** Composer 通过 Mapper 元数据取出的 DRM FourCC、modifier、stride，是否已经能被这条 DSI 管线的 plane 接受，以及内核是否允许带 modifier 的 `ADDFB2`。这发生在 KMS framebuffer 创建和 atomic present 之前（或在「modifier 根本不能 import」这一步被挡住）。

**采集：** 上面的 `logcat -d -s drmhwc:V ...`（分配成功之后、第一次 Present 前后）。

**成功标志：** 没有下列 `drmhwc` 行，并且随后能进入 framebuffer 创建（情况 2 的观察变得有意义）。`BufferInfoMapperMetadata::GetBoInfo()` 能取到 FourCC / modifier / 平面布局；`DrmKmsPlan::CreateDrmKmsPlan()` 没有在非 test-only 路径上失败。

**失败标志（源码已写明；072 因分配失败尚未走到这些路径，是否在本机构建默认级别下全部可见，除已证实的 `E drmhwc` 外标 待核实）：**

- `Failed to get FourCC format err=` / `Failed to get DRM Modifier err=` / `Failed to get Plane Layouts err=` / `Invalid plane layout` —— Mapper 没给出可用元数据。
- `No ADDFB2 with modifier support. Can't import modifier <值>` —— Mapper 给了非 `DRM_FORMAT_MOD_NONE` / `INVALID` 的 modifier，但设备没有 `DRM_CAP_ADDFB2_MODIFIERS`。
- `Plane %d does not supports %c%c%c%c format`（`ALOGV`，必须 `drmhwc:V` 才可能看到）—— plane 的 FourCC 列表不含该格式。若 Verbose 不可见，非 test-only 的 `Failed to create DrmKmsPlan` 是后果，但原因不限于格式（变换、alpha、cursor 等也会让 `IsValidForLayer()` 失败），单独见到这一行不要直接判为情况 1。

**失败后先查：**

1. `/var/tmp/tb371fc-los23-graphics-android16/a16-official-archive/aospless/out_src/bufferinfo/BufferInfoMapperMetadata.cpp` · `BufferInfoMapperMetadata::GetBoInfo()`（约第 107–151 行）：`GraphicBufferMapper::getPixelFormatFourCC` / `getPixelFormatModifier` / `getPlaneLayouts`，stride 来自 `layouts[i].strideInBytes`。
2. `/var/tmp/tb371fc-los23-graphics-android16/minigbm/cros_gralloc/mapper_stablec/Mapper.cpp` · `CrosGrallocMapperV5::getStandardMetadata()`（`PIXEL_FORMAT_FOURCC` 约第 128–130 行，`PIXEL_FORMAT_MODIFIER` 第 131–132 行，`STRIDE` 第 117–118 行，`PLANE_LAYOUTS` 的 `strideInBytes` 第 167–175 行）。
3. 若 FourCC 看起来正常，优先核对 modifier：`/var/tmp/tb371fc-los23-graphics-android16/minigbm/msm.c` · `msm_bo_create_with_modifiers()`（约第 325–339 行）会按 `DRM_FORMAT_MOD_QCOM_COMPRESSED` 优先于 `DRM_FORMAT_MOD_LINEAR` 选择。`DrmPlane::IsValidForLayer()`（`DrmPlane.cpp` 第 223–226、240–242 行）**只检查 FourCC，不检查 modifier**。因此 UBWC 缓冲可能通过情况 1 的平面格式检查，却在情况 2 的 `AddFB2` / atomic 上失败；若情况 2 触发，仍要先回看这个 modifier。

`Mapper.cpp` 成功路径不打印 FourCC/modifier 值；Allocator/Mapper 的 `LOG_TAG` 在已读源码里没有 `#define`，不能编造 logcat tag，故情况 1 以已证实的 `drmhwc` 为准。

---

## 情况 2 · Composer 已收到缓冲，但 KMS framebuffer 创建或 atomic present 失败

**最有区分度的观察：** 元数据已被接受（情况 1 的失败行未出现），但 `drmModeAddFB2` / `drmModeAddFB2WithModifiers` 或 `drmModeAtomicCommit` 返回错误。

**采集：** 同一条 `logcat -d -s drmhwc:V ...`。不要另开探针。

**成功标志：** 一次非 test-only 的 Present 之后，没有下列错误，且管线仍挂在 `DSI-1` 上。源码在 `CommitFrame()` 成功时没有 `ALOGI` 成功行（`DrmAtomicStateManager.cpp` 约第 277–280 行只在失败时打 `Failed to commit pset`），因此「提交成功」只能由「已走到 Present 且无这些 ALOGE、也没有 072 那种因 SurfaceFlinger 崩溃而出现的 `Detaching the pipeline 'DSI-1'`（`graphics-targeted.txt` 第 1324 行）」来推断。这条正向成功签名标 **待核实**。

**失败标志：**

- `could not create drm fb <err>` —— `DrmFbImporter` 里 `drmModeAddFB2` 或 `drmModeAddFB2WithModifiers` 失败。
- `Unable to create framebuffer object for layer ... slot ...` —— Composer 已拿到 `BufferInfo`，但 `HwcLayer::ImportFb()` 没有得到 `fb`。
- `Failed to commit pset ret=... errno=...`（以及可能同时出现的 `Test-only ret=...`）、`Composite failed for pipeline DSI-1`、`Failed to apply the frame composition ret=...`。

**失败后先查：**

1. `/var/tmp/tb371fc-los23-graphics-android16/a16-official-archive/aospless/out_src/drm/DrmFbImporter.cpp` · `GetOrCreateFbId()` / 创建路径（约第 41、56、65–88、128、147 行）：prime import、`HasAddFb2ModifiersSupport()`、`drmModeAddFB2` / `drmModeAddFB2WithModifiers`。能力位在 `DrmDevice.cpp` 第 88–92 行，来自 `DRM_CAP_ADDFB2_MODIFIERS`。
2. 若 framebuffer 已建立仍不能上屏：同树 `drm/DrmAtomicStateManager.cpp` · `CommitFrame()` / `ExecuteAtomicCommit()`（约第 251–255、277–280、368–380 行），以及 `hwc/HwcDisplay.cpp` · `CreateComposition()`（约第 888–890 行）。
3. 上层入口：`hwc/HwcLayer.cpp` · `ImportFb()`（第 79–89 行）及第 37–41 行的 framebuffer 对象失败日志。

---

## 情况 3 · KMS 没有报错，但 RenderEngine／EGL 没有可见内容，或没有到物理屏

**最有区分度的观察：** 情况 2 已通过（无 FB/atomic 错误），再同时看 RenderEngine 是否仍 fatal，以及物理屏上是否出现新画面。连接器 `connected` + `enabled` + 背光 `128` **不能**单独当作已出帧。

**采集：** 同一条 logcat，加上与 072 终态相同的连接器快照，并直接看物理屏。不要用未经本次日志证实的截图命令代替看屏。

**成功标志：** `RenderEngine` 不再出现 fatal；物理屏上能看到 Android 画面（文档 38 写的桌面／左右半屏验收）。仅有 `card0-DSI-1` 已连接、模式 `2944x1840`、`enabled`、背光 `128` 不够。

**失败标志：**

- KMS 错误行未出现，但 `RenderEngine` 仍 fatal。072 的原文是 `output buffer not gpu writeable`（`graphics-targeted.txt` 第 1266 行），那是分配返回 5 之后的结果；Allocator 已成功后若再出现这条或新的 RE/EGL fatal，仍归情况 3，不要倒回去改 KMS 提交。
- RE 安静、atomic 也未报错，连接器快照仍是 `connected` / `enabled` / 背光 `128`，但物理屏没有新的 Android 帧。072/073 在 SurfaceFlinger 已崩溃、没有首帧时，就已经是这组连接器读数（文档 38、39；`final-state-before-return.txt` 第 151–154 行）。

**失败后先查：** 先确认 log 里没有情况 2 的 FB/atomic 错误，再查 RenderEngine／EGL 路径。文档 39 已记录 GSI 含 ANGLE 库，但属性为 `ro.hardware.egl=adreno`，软件或 Mesa 路径仍需独立验证。Composer 侧不要先改 `DrmFbImporter`。本轮未在指定材料里见到一次成功的截图或 EGL 出帧日志，具体 EGL 符号标 **待核实**。

---

## 截图、KMS 提交、物理屏可见：不能互相替代

| 观察 | 能证明 | 不能证明 |
| --- | --- | --- |
| 截图（screencap 或类似） | 至多证明 SurfaceFlinger／RenderEngine 还能产出一张可被抓取的缓冲 | 不能证明这张图经过 KMS 扫出到 `card0-DSI-1`，也不能证明玻璃上可见。072 的 `displays.txt` 只有 2 字节、没有可用截图；截图工具在本机是否可用、抓到的是哪一条路径，标 **待核实**。不要用截图代替看屏，也不要用截图成功反推 atomic 已成功。 |
| 一次成功的 KMS commit | 内核接受了该次 atomic 状态（plane/CRTC 上有 FB）。本树用「无 `Failed to commit pset` / 无 `Failed to apply the frame composition`」近似，正向成功日志 **待核实** | 不能证明缓冲里有正确像素（可能是黑帧或未初始化），也不能证明面板真正显示了这些像素。 |
| 物理屏可见 | 从合成到玻璃的端到端结果 | 若什么都看不见，单凭这一项无法区分情况 1、2、3，必须用上面三条日志观察分流。连接器已 enable、背光非零，在 072 无首帧时就已经成立。 |

---

## 结论（会改变 Codex 下一步上机选择）

先看情况 1：若 Mapper 元数据缺失、plane 拒 FourCC，或出现 `Can't import modifier`，就去改 minigbm MSM 的格式／stride／modifier（尤其是 `DRM_FORMAT_MOD_QCOM_COMPRESSED` 是否该退回 `LINEAR`），不要先调试 atomic。若情况 1 通过而情况 2 失败，把问题放在 `DrmFbImporter` / `drmModeAddFB2*` / `drmModeAtomicCommit` 与内核 framebuffer 路径；但若失败伴有非 LINEAR 的 modifier，仍要先回查 `msm_bo_create_with_modifiers()`，因为 plane 检查不看 modifier。若情况 2 也通过而情况 3 失败，KMS 已接受提交，下一刀是 RenderEngine／EGL（含文档 39 的 `ro.hardware.egl=adreno` 与 ANGLE 并存），以及确认画面是否真的到了物理屏——不要再回头重做 Allocator 分配，也不要把 `card0-DSI-1` 的 connected/enabled/背光 128 当成已经出帧。
