# RenderEngine / gralloc / Mesa 25.2.8 配套审计（不上机）

- 冻结：`940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`。只读 test-143/144 的 logcat、kmsg、`stage3-egl-audit.txt`。
- 本稿解释用户态图形分配失败链，**不宣称这是整机硬锁死根因**。证据最高到 E3。公开资料与仓库历史文档会单独标明，不等于本机本轮已证实。

## 1. 设备上实际看见的链条（两轮同模式）

时间用 logcat 墙钟（未同步 RTC：`1970-01-01 00:xx`，数值上接近内核 uptime，见收敛方案中的时间基说明）。

### 1.1 qdgralloc 打不开 `/dev/ion`，Mesa 立刻走 fallback

| 轮次 | 次数（ion 失败 / fallback） | 首条 | 末条（含 Stage3 SF） |
|---|---|---|---|
| 143 | 51 / 51 | `00:01:50.039` pid 915 `qdgralloc: Init: Failed to open ion device - No such file or directory` | `00:05:09.564` **pid 15384**（Stage3 SurfaceFlinger） |
| 144 | 54 / 54 | `00:01:47.092` pid 928，同样文案 | `00:04:16` 段落后于 SF pid **12032** 再出现 fallback |

紧接着同一进程、同一线程出现：

```
I MESA: Using fallback gralloc implementation
```

143 首对：ion 失败 `00:01:50.039` pid 915，fallback `00:01:50.067` 同一 pid/tid。144 首对：`00:01:47.092` / `00:01:47.117` pid 928。次数一一对应（51/51、54/54）。

公开对应（**不是**本机源码实证）：Mesa `src/util/u_gralloc/u_gralloc_fallback.c` 在选中回退实现时打印 `Using fallback gralloc implementation`。本机顺序表明 Mesa 先走 qdgralloc，ion 节点不存在后落入 fallback。

kmsg 中 `/dev/ion`、`dma_heap` / `dma-buf` 字符串计数为 0。用户态则稳定报 `No such file or directory`。与“6.18.65 走 dma-buf、旧 vendor 仍走 `/dev/ion`”的已知平台差异一致，作为 E2/E3 观察写下；**本文未解剖内核 ION 代码**。仓库 `docs/PORTING/39-...TEST-073-SYSTEM-DMA-HEAP.md`（同一冻结点）曾记录当时 `/dev/dma_heap` 仅有 `system` 堆，那是历史测试，不是 143/144 现场节点清单。

### 1.2 minigbm AIDL 在 DSI 延迟到期后才起来

`vendor.graphics.allocator` 被 init 拉起两次（143）：

- 102.729s pid **813**，105.330s exit status 1
- **186.421s** pid **6851** = logcat `android.hardware.graphics.allocator-service.minigbm`

DSI/PHY 日志在约 185.5s 已有活动（`tb371fc_dsi_delay_ms=180000` 到期附近）。minigbm 出现在其后约 1s。

| 轮次 | minigbm 启动（logcat） | pid | 约 2s 后 RGBA_FP16 | Stage3 附近第二次 |
|---|---|---|---|---|
| 143 | `00:03:06.455`（≈186.455s） | 6851 | `00:03:08.467` | `00:05:10.430`（SF pid **15384**，约 309.37s 拉起后 ~1s） |
| 144 | `00:03:08.606`（≈188.606s） | 7273 | `00:03:10.598` | `00:04:17.280`（SF pid **12032**；SF 于约 253.3s 拉起，此条约 257.28s） |

同时有警告：

```
W ...minigbm: Thread Pool max thread count is 0. Cannot cache binder as linkToDeath cannot be implemented.
   serviceName: android.hardware.graphics.allocator.IAllocator/default
```

以及 permissive 下的 SELinux：`avc: denied { find } ... name=mapper/minigbm`，调用方包括 `hal_graphics_composer_default`、`surfaceflinger`、`bootanim`。permissive=1，所以当时没有被强制拦住，但 enforcing 前必须补策略。

### 1.3 `ints(34/23)`：句柄布局对不上

在 minigbm 起来之后，同一批进程开始报：

```
E qdgralloc: Invalid gralloc handle (at 0x...): ver(12/12) ints(34/23) fds(2/2)
```

计数：143=962，144=804。版本与 fd 数相符（12/12、2/2），**int 数为实参 34、期望 23**。

公开类比（**不是**同一处 34/23 的现成补丁）：LineageOS 设备树里常见 `qdgralloc: ... ver(12/12) ints(23/22) fds(2/2)`，用 `TARGET_GRALLOC_HANDLE_HAS_RESERVED_SIZE` 把期望 int 从 22 调到 23。那是 23/22，**不能直接当成 34/23 的修复**。34/23 只说明：校验方（仍链着 qdgralloc 的校验逻辑）按 23 个 int 的 QCOM private handle 来看，而手里的 handle 带 34 个 int——典型是混用了两套 allocator/mapper（minigbm 产出的句柄被 qdgralloc 校验）。本轮没有对 private_handle_t 做结构体对照，不上机尝试该宏。

时间上，Invalid handle 与 RGBA_FP16 / `Failed to allocate` 叠在同一瞬间，例如 143：`00:03:08.466` invalid → `00:03:08.467` minigbm `Failed to convert descriptor. Unsupported format RGBA_FP16` → 同秒 `GraphicBufferAllocator` 失败。Stage3 末次三条同样贴在一起（143 的 15384，144 的 12032）。

### 1.4 format 22 / RGBA_FP16 / usage 100

```
E GraphicBufferAllocator: Failed to allocate (128 x 128) layerCount 1 format 22 usage 100: -2147483648
```

两轮各 **正好 2 条**，与 `Failed to allocate`、`128 x 128`、`format 22` 计数相同。

- **format 22** = `HAL_PIXEL_FORMAT_RGBA_FP16`（0x16）。minigbm 同步打印 `Unsupported format RGBA_FP16`，二者一致。
- **128×128** 是 RenderEngine / Skia 常见的 scratch / 提示纹理尺寸，不是面板 2944×1840。
- **usage 100**：AOSP `GraphicBufferAllocator` 用 `%u` 打印，是十进制 100（0x64），**不要写成 0x100**（那是 256）。本轮不硬解具体 usage 位；若要解读需对照当时的 AOSP 头文件，标记为不确定。
- 返回值 **-2147483648** = `0x80000000` / `INT32_MIN`，常见于 Android `status_t` 的 UNKNOWN/失败，不是 POSIX errno。

第一次失败发生在 minigbm 启动后约 2.0s（两轮一致）；第二次在 Stage3 的 SurfaceFlinger pid 上（143 的 15384 对齐 ACK；144 的 12032 对齐 ACK，墙钟比 SF 拉起大约晚 4s，仍是该 SF 进程）。

pid 6758 / 7192 的第一次失败出现在早期仍在跑的 SurfaceFlinger 上（minigbm 启动后 mapper 拒绝 FP16），与 Stage3 那次是同一类错误、两个时刻。

---

## 2. 本机已见属性 vs 公开 / 仓库配套（标明出处）

### 2.1 stage3-egl-audit（两轮一致，摘录里**没有** `ro.hardware.gralloc`）

| 属性 | 设备取值 |
|---|---|
| `ro.hardware.egl` | `mesa` |
| `ro.hardware.vulkan` | **`adreno`** |
| `ro.gfx.driver.1` | **`com.qualcomm.qti.gpudrivers.kona.api30`** |
| `ro.hwui.use_vulkan` | 空 |
| `vendor.opengles.version` | `196610`（GLES 3.2） |
| `debug.sf.hw` / `debug.egl.hw` | `0` / `0` |
| `init.svc.gpu` | `running`（143 pid 912；144 pid 925） |
| `init.svc.surfaceflinger`（审计当时） | `stopped`（即将 Stage3 再拉） |
| `init.svc.vendor.hwcomposer-3` | `running` |

文件系统：`/dev/dri/card0` 与 `renderD128` 存在；`/system/lib64/egl`、`/system/lib/egl` 不存在。`/vendor/lib64/egl` **同时**有 `libEGL_mesa.so`、`libGLESv2_mesa.so`、`libgallium_dri.so` 与 `libEGL_adreno.so` / `libGLESv2_adreno.so`。`/vendor/lib/egl` 只有 Adreno 侧。logcat 中 `ro.hardware.gralloc`、`Freedreno` 字符串为 0。`stage3` 摘录也没有 `vendor.minigbm.debug`、`persist.graphics.egl`、`mesa.loader.driver.override`。

### 2.2 公开参考（不是设备已证实）

- Mesa 25.2.8 发布说明：https://docs.mesa3d.org/relnotes/25.2.8.html（2025-12-04 的 bugfix 发布，SHA256 `097842f3e49d996868b38688db87b006f7d4541e93ce86d2f341d8b3e7be7c93`）。
- 面向 Android 主线 / Freedreno 的常见属性组合（LineageOS mainline generic、社区 device.mk 等公开树）：
  - `ro.hardware.egl=mesa`
  - `ro.hardware.vulkan=freedreno`（或 turnip 对应名，**不是** `adreno`）
  - `ro.hardware.gralloc=minigbm` 或 `minigbm_msm`
  - 常见附加：`vendor.minigbm.debug=nocompression`，有时 `mesa.loader.driver.override=msm`、`mesa.libgl.drivers.path=/vendor/lib64/dri:...`
- Mesa 回退日志见上文 `u_gralloc_fallback.c`。

### 2.3 同一冻结点的仓库文档（历史，不是 143/144 新测）

- `docs/PORTING/40-...TEST-074-MINIGBM.md`：离线组 Mesa **25.2.8** r30，当时 dumpsys 报 `freedreno, FD650, OpenGL ES 3.2 Mesa 25.2.8`；Allocator/Mapper 修正后仍有 128×128 EGL 问题与黑屏。那是 074 现场，不是本轮。
- `docs/PORTING/43-...TEST-077-GRAPHICS-VENDOR.md`：镜像含 `ro.hardware.egl=mesa` 与 **`vendor.minigbm.debug=nocompression`**。
- `docs/PORTING/13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md`：目标栈为 Mesa（Freedreno GLES + Turnip Vulkan）+ `minigbm_msm` + drm_hwcomposer。

### 2.4 差异摘要

| 配套期望（公开/规划） | 143/144 已见 |
|---|---|
| `ro.hardware.egl=mesa` | 已是 `mesa` |
| `ro.hardware.vulkan=freedreno` | 仍是 **`adreno`** |
| 不要再走 QTI 闭源 GPU 驱动包 | 仍有 **`ro.gfx.driver.1=com.qualcomm.qti.gpudrivers.kona.api30`**，且 vendor 下 Mesa/Adreno EGL 并存 |
| `ro.hardware.gralloc=minigbm` 或 `minigbm_msm` | **stage3 摘录未包含该属性**；运行时却同时出现 qdgralloc 校验与 minigbm AIDL |
| `vendor.minigbm.debug=nocompression` | 摘录未见 |
| 分配走 dma-buf / minigbm，而不是 `/dev/ion` | 用户态 qdgralloc 与 *sprpcd 仍打开 `/dev/ion` 并失败 |

EGL 已指向 Mesa，但 Vulkan/驱动包/gralloc 选择仍像旧 vendor 与开源栈叠在一起。这足以解释 “Mesa fallback + qdgralloc 校验 34/23 + minigbm 拒 FP16” 的并存，不必引入锁死因果。

---

## 3. 建议方案（只出方案，不上机）

按可逆、可回滚排列。每一步失败则恢复属性/服务，不进入下一步。

1. **明确唯一 allocator**：确认并设置 `ro.hardware.gralloc=minigbm`（或本机实际二进制对应的 `minigbm_msm`），避免进程继续链到 qdgralloc 的 handle 校验。回滚：删属性或改回原值（本轮摘录未见原值，上机前先 `getprop` 备案）。
2. **对齐 Vulkan / 驱动选择（评估项，不默认改）**：对照规划把 `ro.hardware.vulkan` 从 `adreno` 改为 `freedreno`（或 Turnip 所用名），并评估是否清掉 `ro.gfx.driver.1` 的 QTI 包，以免 SurfaceFlinger/HWUI 混载。改动前先备案当前值；这可能影响已能加载的 GLES 路径，必须可回滚。
3. **补齐 077 已用过的调试属性**：`vendor.minigbm.debug=nocompression`（公开树与仓库 077 都出现过）。标明这是历史/公开做法，143/144 未测效果。
4. **RGBA_FP16**：在 minigbm 未声明支持前，让 RenderEngine/Skia 改走未压缩 8bit 中间格式，或给 minigbm 补 FP16。128×128 format 22 的失败与进桌面闪纹理有关，仍**不是**锁死证明。
5. **SELinux**：`mapper/minigbm` 的 `find` 拒绝在 permissive 下只留痕迹；切 enforcing 前要有 allow。
6. **不要**为了图形去恢复 `/dev/ion` 当主路径——与 6.18 dma-buf 方向相反。旧 vendor *sprpcd / qdgralloc 对 ion 的依赖应视为待剥离，而不是要在 6.18 上把 ION 装置回去（后者需要单独的内核/驱动评审，超出本审计）。
7. minigbm “Thread Pool max thread count is 0” 只作配置提醒，本轮没有证明它导致分配失败。

验收（将来上机，不在本轮做）：`dumpsys SurfaceFlinger` 或 EGL 字符串出现 Freedreno/FD650/Mesa 25.2.8；`getprop ro.hardware.gralloc` 非空且与正在跑的 AIDL 服务一致；format 22 不再在 SF 拉起瞬间失败；Invalid handle `ints(34/23)` 消失或显著下降。即使全部通过，也只说明图形栈自洽，**不证明锁死已解**。
