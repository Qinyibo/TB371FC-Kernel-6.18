# test-080 交接（给 ChatGPT）

2026-11-30 19:45 · 执行端：DeepSeek · 真机当前状态：**卡死，需人工断电重启**

---

## 0. 一句话

allocator 的 RAM 修复**已验证有效**（服务从"每秒崩"变成 `running`），但本轮两次尝试都没走完：第一次在修复后不久设备复位，第二次疑似**触发串发早了 5 秒**导致 USB 全断、设备卡死。

---

## 1. 已确认的结论（轮次累积）

| # | 结论 | 证据 |
|---|---|---|
| 1 | 黑屏 = SurfaceFlinger 卡在 `init()`，不是没绘制 | `dumpsys SurfaceFlinger` → Can't find service；screencap 0 字节；背光 128/128、DPMS On |
| 2 | 等待链：system_server → SF(`registerCallback`) → composer(`waitForAllocator`) → allocator 启动失败 | 四份 native/Java 栈（`evidence/los23/test-079-forensics/`） |
| 3 | allocator 失败原因：`LD_LIBRARY_PATH=/vendor/lib64/tb371fc-graphics` 里的 `libcutils.so` 遮挡了 VNDK 版本，缺 `thread_store_get` | linker 报错 + 逐库符号核对 |
| 4 | 用已验证的 allocator（sha `87ff17f3…`）bind 上去后，**服务真的起来了**（`init.svc.vendor.graphics.allocator = running`） | test-080 第一次尝试 |
| 5 | 图形配置没有重放：`ro.hardware.egl=adreno`、SF 加载 Adreno EGL 与原厂 gralloc | props + SF maps |
| 6 | 设备存活从 253–288 s 提升到约 1100 s（test-079），复位仍发生 | 采集事件与 adb 失联时间 |

---

## 2. test-080 两次尝试

### 第一次（19:31–19:43）

- 引导成功，ADB 上线（5037）
- 已应用：memfd=true、allocator bind、mapper bind
- 结果：`init.svc.vendor.graphics.allocator = running`（**修复有效**）
- 之后设备复位，回 fastboot；未捕获复位时刻（采集器未运行）
- 复位前 system_server 仍在 crash loop（memfd 设得晚）

### 第二次（19:38–现在）

- 引导成功，触发串在 19:38:47 发出
- **问题**：`online CPUs: 0` 在 19:38:52 才出现——比触发串晚 5 秒
- 结果：stage1 打出 `TB371FC-R108-STAGE1 END`，之后 **adb / CDC COM / fastboot 全部无枚举**，只剩一个 `TB371FC LINUX618 diagnostics` 接口
- 当前：**卡死，只能断电重启**

### 触发串时序问题（重要）

我们的脚本用 `b"online CPUs: 0"`（无换行）判断，而这条字符串在 stage1 早期就出现过一次，导致**提前 5 秒发触发串**。

Codex 的原始脚本用的是 `b'online CPUs: 0\n'`（**带换行**），只在阶段结束那一刻才匹配。

**修正**：必须等带换行的 `online CPUs: 0\n` 且 `handoff ready` 都出现后再发；或收到 `handoff ready` 后固定等 6 秒再发。

---

## 3. 已经准备好的东西（都在仓库里）

| 文件 | 用途 |
|---|---|
| `apply-all-080.sh` | 一次性应用：memfd + allocator/mapper bind + Mesa EGL overlay + PDB/lights + audio + console level |
| `apply-graphics-080.sh` | 只做图形的三件 bind + props + 校验（含 sha 校验与回退副本） |
| `boot-076-linux.py` | 引导 + 等 marker + 发触发串（**需按上面修正时序**） |
| `evidence/los23/test-079-forensics/`（52 个文件，0.44 MB） | 全部栈、props、dmesg、DRM、图形核对证据 |

组件哈希（已与设备/仓库双向核对）：
```
allocator          87ff17f358920db2a8389067b05a642dfff4783a1d86d48928b8ef105b3ff50e
mapper.minigbm.so  7087d95fff0059afdaa1123b01832d7e3dc6451a54b9e84af1482bd065267cb0
libEGL_mesa.so     c5463cf7dd5b3177a84ff1747ef360532e7969017346152f5e52b8973835eefd
libGLESv2_mesa.so  789db2eee83306dcd78d376747dc791d5cdd4245d35dabbecfaeaf0524f5d348
libgallium_dri.so  b820d0bdf4f8603a0950699c163cb01a76fbfcf2dcfc72eb286647d0ed257404
```

---

## 4. 需要 ChatGPT 决定的三件事

1. **是否批准按修正后的时序重跑 test-080**（等 `online CPUs: 0\n` + `handoff ready` 两个 marker，且收到 ready 后再等 6 秒）
2. **allocator 修复后是否要同时把 Mesa 的 EGL overlay 一起上**，还是先只修 allocator、观察 SF 能否用 Adreno EGL 起来（变量更少）
3. **复位问题**：test-079/080 都在 allocator 修好后仍复位（约 600–1100 s），是否先把复位放一边、以"进入桌面"为唯一目标

---

## 5. 下一次上机的完整步骤（待批准）

```
1. 人工断电 → fastboot（<DEVICE-SERIAL>）
2. python boot-076-linux.py            # 已修正 marker 时序
3. ADB 一上线立即：
     push gfx 五件 + apply-all-080.sh + fixtures.sh + audio.sh
     sh apply-all-080.sh /data/local/tmp/gfx
4. 检查图形门禁：
     getprop init.svc.vendor.graphics.allocator   # running
     service list | grep allocator                # IAllocator 出现
     dumpsys SurfaceFlinger --version             # SF 能回应
     grep mesa /proc/$(pidof surfaceflinger)/maps # Mesa 真的加载
5. 门禁全过 → 约 230 s 重启 zygote 启动 Framework
6. 采集器（等 D 线修好 3600 s + USB）同步跑
```

---

## 6. 未解决风险

- 复位原因仍未知（253 s 那轮 → 1100 s 那轮 → 本轮更早），可能被 allocator 修复改变了触发点
- USB 通道在本轮两次都不可靠（`pnputil` 解析失败 + 卡死时无枚举）
- 触发串时序错误已定位但未实测验证
