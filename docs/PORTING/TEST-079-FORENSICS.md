# test-079 现场取证：StartDisplayManager 阻塞的完整等待链

2026-11-30 19:15–19:25 · 设备存活窗口（uptime 549–700 s）· 全部只读
主机侧证据目录：`D:\capture\test-079\forensics\`

---

## 0. 一句话结论

**整条链的根在 AIDL allocator 服务起不来。**

```
system_server 主线程   SurfaceControl.nativeGetCompositionDataspaces（等 SF）
   ↑ DisplayManagerService.<init>:670
SurfaceFlinger 主线程  AidlComposer::registerCallback（等 composer）
   ↑ SurfaceFlinger::init():604
composer HAL (pid 1023) waitForAllocator()（等 allocator）
   ↑ Gralloc5Mapper → GraphicBufferMapper → ResourceManager::Init
allocator 服务          启动即崩：cannot locate symbol "thread_store_get"
   ↑ LD_LIBRARY_PATH=/vendor/lib64/tb371fc-graphics 里的 libcutils.so 遮挡了 VNDK 的 libcutils.so
```

**修复方向**：不要让 `/vendor/lib64/tb371fc-graphics` 里的通用库（`libcutils.so`、`libbase.so`、`libutils.so`、`libhardware.so`、`libhidlbase.so`、`libc++.so`）遮挡 VNDK 的同名库；只保留图形专用库。

---

## 1. system_server：卡在 DisplayManagerService 构造

`/data/anr/trace_00`（pid 11984，19:14:54 SIGQUIT）：

```
"main" prio=5 tid=1 Native
  native: #01 ... libc.so (__futex_wait_ex+144)
  at android.view.SurfaceControl.nativeGetCompositionDataspaces(Native method)
  at android.view.SurfaceControl.getCompositionColorSpaces(SurfaceControl.java:2597)
  at com.android.server.display.DisplayManagerService.<init>(DisplayManagerService.java:670)
  at com.android.server.display.DisplayManagerService.<init>(DisplayManagerService.java:630)
```

- 主线程 wchan = `__futex_wait`
- 这不是普通 futex，是 **binder 同步调用未返回**：`nativeGetCompositionDataspaces` 是向 SurfaceFlinger 的同步请求
- 因此 `StartDisplayManager` 永远返回不了 → SystemServer 不会继续 → `activity/window/package` 都不会注册（实测三者均 `not found`）

## 2. SurfaceFlinger：卡在向 composer 注册回调

`debuggerd -b 678`：

```
"surfaceflinger" sysTid=678
  #00 libc.so (__ioctl+8)
  #02 libbinder.so (IPCThreadState::transact)
  #03 libbinder.so (BpBinder::transact)
  #04 libbinder_ndk.so (AIBinder_transact)
  #05 android.hardware.graphics.composer3-V4-ndk.so (BpComposer...)
  #06 surfaceflinger (Hwc2::AidlComposer::registerCallback(ComposerCallback&)+252)
  #07 surfaceflinger (SurfaceFlinger::init()+604)
  #08 surfaceflinger (main+316)
```

- SF 在 `init()` 里同步调用 composer 的 `registerCallback`，等不到返回
- 同一进程其余线程都在 `binder_ioctl_write_read`（线程池等消息），980 线程在 `do_sys_poll`

## 3. composer HAL：卡在等 allocator 服务

`debuggerd -b 1023`（`android.hardware.composer.hwc3-service.drm`）：

```
"android.hardwar" sysTid=1023
  #03 libbinder.so (CppBackendShim::waitForService)
  #04 libbinder_ndk.so (AServiceManager_waitForService)
  #05 libui.so (android::waitForAllocator())
  #06 libui.so (android::getInstance())
  #07 libui.so (Gralloc5Mapper::Gralloc5Mapper())
  #08 libui.so (GraphicBufferMapper::GraphicBufferMapper())
  #09 (Singleton<GraphicBufferMapper>::getInstance)
  #10 (BufferInfoMapperMetadata::CreateInstance)
  #11 (BufferInfoGetter::GetInstance)
  #12 (ResourceManager::Init()+1296)
  #13 (ComposerClient...)
```

- composer 在初始化阶段就要构造 `Gralloc5Mapper`，它 `waitForService("android.hardware.graphics.allocator.IAllocator/default")`
- 每秒重试一次，日志：`W ServiceManagerCppClient: Waited one second for android.hardware.graphics.allocator.IAllocator/default`

## 4. allocator 服务：启动即崩（根因）

init 每次被 servicemanager 拉起后立刻退出：

```
I init: starting service 'vendor.graphics.allocator'...
I init: ... started service 'vendor.graphics.allocator' has pid 20482
F linker: CANNOT LINK EXECUTABLE ".../android.hardware.graphics.allocator-service.minigbm":
          cannot locate symbol "thread_store_get" referenced by
          "/apex/com.android.vndk.v30/lib64/libbinder.so"
I init: Service 'vendor.graphics.allocator' (pid 20482) exited with status 1
```

服务定义（`/vendor/etc/init/allocator.minigbm.rc`）：

```
service vendor.graphics.allocator /vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm
    class hal animation
    interface aidl android.hardware.graphics.allocator.IAllocator/default
    user system
    group graphics drmrpc
    setenv LD_LIBRARY_PATH /vendor/lib64/tb371fc-graphics
    disabled
    oneshot
```

## 5. 为什么缺符号：动态库遮挡

| 事实 | 证据 |
|---|---|
| `thread_store_get` 由 **VNDK 的 libcutils.so** 导出 | `/apex/com.android.vndk.v30/lib64/libcutils.so` → `strings` 命中 1 |
| 我们的图形目录里也有一份 **libcutils.so**，但它不导出该符号 | `/vendor/lib64/tb371fc-graphics/libcutils.so` → 0 命中 |
| 服务把该目录放在 `LD_LIBRARY_PATH` 最前 | rc 里的 `setenv LD_LIBRARY_PATH /vendor/lib64/tb371fc-graphics` |
| 目录里还有 6 个通用库会一起遮挡 | `libbase.so`、`libc++.so`、`libcutils.so`、`libhardware.so`、`libhidlbase.so`、`libutils.so` |
| `/system/lib64/libc.so` 也不导出该符号 | 0 命中 |

→ 加载器给 libbinder 解析 `libcutils.so` 时，**先命中图形目录里那份**，于是 `thread_store_get` 找不到，链接失败。

## 6. 为什么之前几轮没暴露

- 之前的轮次要么在 Phase 500/550 就复位了，要么 framework 卡在别处
- 这一轮 PDB fixtures 生效、复位没发生，才第一次走到 `StartDisplayManager`，于是把这个一直存在的 AIDL allocator 缺陷暴露出来
- 这与仓库里已有的判断一致：minigbm 只提供了 libgbm / gralloc.minigbm，**AIDL allocator 服务是后补的壳**，其依赖闭包没有按 VNDK 对齐

## 7. 最小候选修复（待 ChatGPT 批准，本轮未执行）

**方案 R1（首选，不改代码）**：把通用库从 `/vendor/lib64/tb371fc-graphics` 移走（或改名），只保留图形专用库：

```
保留：android.hardware.graphics.* / libdrm.so / libgralloctypes.so / libui.so（若确认需要）
移出：libbase.so / libc++.so / libcutils.so / libhardware.so / libhidlbase.so / libutils.so
```

- 依据：这些通用库在 `/system/lib64` 或 VNDK 里都有正确版本；服务只需要图形专用库
- 风险：若某个图形库确实依赖私有的 libui/libbase 变体，会转而使用系统版本，需要一次实机验证

**方案 R2**：改 rc 的 `LD_LIBRARY_PATH`，只把图形专用库单独放到一个子目录（如 `tb371fc-graphics/aidl`），避免任何通用库进入搜索路径。

**方案 R3（兜底）**：重建 allocator 服务，显式链接 VNDK 的 libcutils/libbase，并做 `readelf --dyn-syms` 逐符号核对。

**验证判据（任一方案）**：
1. `init.svc.vendor.graphics.allocator` = running 且不退出
2. `service list` 出现 `android.hardware.graphics.allocator.IAllocator/default`
3. composer pid 1023 的栈不再停在 `waitForService`
4. SurfaceFlinger 完成 `init()`，出现 `SurfaceFlinger` 正常日志
5. system_server 越过 `StartDisplayManager`，`service check activity` = found
6. `sys.boot_completed` 有推进，实体屏出现内容

## 8. 与「整机复位」的关系

本轮设备 **uptime 700+ 秒仍然存活**，没有复位。
说明：**PDB fixtures 生效后，复位不再发生在 253–288 s**；当前的阻塞是图形栈的 AIDL allocator，与复位是两个问题。

复位是否被推迟还是被绕过，需要下一轮在 allocator 修好后才能判断——因为只有真正进入桌面，才知道复位是否还发生。

## 9. 证据文件清单（`D:\capture\test-079\forensics\`）

```
01-uptime / 02-boot / 03-ps-all
10-ss-pid / 11-ss-threads / 12-ss-wchan / 13-ss-status / 14-ss-tasks / 15-ss-kstacks
20-sf-pid / 21-sf-threads / 22-sf-wchan / 23-sf-stacks
30-hal-procs / 40-drm-cards / 41-drm-debug / 42-drm-fbmod
50-dmesg-tail / 51-dmesg-fence / 52-dmesg-stall
60-sf-dumpsys / 61-display / 62-props / 63-hw-libs / 64-maps-sf
70-sf-native-stack / 71-composer-native-stack
72-allocator-check / 73-allocator-service / 74-allocator-rc
75-symbol-provider / 76-graphics-dir / 77-shadow-check / 78-libbinder-deps / 79-apex-symbol
anr-latest.txt（system_server Java 全线程转储）
```

---

## 10. 附加图形诊断（黑屏 vs 未绘制）

证据目录：`D:\capture\test-079\graphics\`

### 10.1 结论

**黑屏是「SurfaceFlinger 根本没起来」，不是「已绘制但没显示」。**

| 检查 | 结果 | 含义 |
|---|---|---|
| `dumpsys SurfaceFlinger` | `Can't find service: SurfaceFlinger` | SF 卡在 `init()`，**尚未注册 binder 服务** |
| `screencap -p` | 0 字节（超时） | 依赖 SF，必然失败 |
| `dumpsys display` | `Can't find service: display` | 同上 |
| DPMS | `On` / `On` | 面板供电正常 |
| 背光 brightness / actual | `128` / `128` | **背光亮着**，与用户描述一致 |
| DRM 连接器 | `card0-DSI-1` connected | 屏幕链路在 |
| `service.bootanim.progress` | 90 | 只是残留属性；SF 未 init，bootanim 服务不会被拉起 |

### 10.2 图形配置**没有**按 test-075 重放

| 项 | 本轮实测 | test-075 期望 |
|---|---|---|
| `ro.hardware.egl` | **adreno** | Mesa（需 `persist.graphics.egl` 或改 ro 属性） |
| `persist.graphics.egl` | **未设置** | 应指向 mesa |
| SF 加载的 EGL | `libEGL_adreno.so` / `libGLESv2_adreno.so` | `libEGL_mesa.so` / `libGLESv2_mesa.so` |
| SF 加载的 gralloc | `gralloc.kona.so`（QTI） | minigbm mapper/allocator |
| `vendor.minigbm.debug` | **不存在** | `nocompression` |
| `/vendor/lib64/hw/mapper.minigbm.so` | 1,324,528 B（在位） | 应被使用 |

**说明**：本轮启动走的是原厂 Adreno 图形路径，不是开源栈；而 composer 却是开源 `composer3-service.drm`，两者混搭。

### 10.3 两层问题要分开

1. **allocator 服务链接失败**（第 5 节）：直接挡住 composer → SF → Framework，是本轮黑屏的直接原因
2. **开源图形栈未重放**：即使 allocator 修好，当前 EGL/gralloc 仍是 Adreno 路径；是否影响出图，要看 SF 能否用 Adreno EGL + 开源 composer 组合起来

### 10.4 未能取得的内容

- `/sys/kernel/debug/dri/0/{state,framebuffer,crtc-*}`：debugfs 未挂载，`No such file or directory`
- 因此 DRM framebuffer modifier 是否线性 0x0 **无法从 debugfs 确认**；需下一轮先挂 debugfs 或改用 `dumpsys SurfaceFlinger` 的 buffer 信息

---

## 11. 复位时刻与本轮采集缺口

- 设备在 uptime **约 1100 s**（19:24–19:26）从 adb 消失，随后出现在 fastboot（`<DEVICE-SERIAL> fastboot`）
- **采集器在 19:19:30 因 `--seconds 900` 到点自行结束**，因此复位时刻**没有被采集到**
- 这是本轮采集设计的缺陷：900 s 短于实际存活时间；下一轮必须改为「跑到复位或 >=1800 s」
- 另：USB 通道全程 `pnputil sample invalid`，即使采集器还在也拿不到 USB 断开时刻

### 与往轮的对比

| 轮次 | 存活 | 结束方式 |
|---|---|---|
| 076 各轮 | 253–288 s | 复位 |
| test-079 | **约 1100 s** | 复位（未捕获） |

PDB fixtures + lights 修复后，存活时间从约 4.5 分钟延长到约 18 分钟；**复位仍然发生，但被大幅推迟**。