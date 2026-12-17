# test-081 交付与交接（2026-11-30 20:50）

**一句话：** 四条离线线全部收口，test-081 候选镜像已经打好并通过 `fsck`；现在**卡在一个需要裁决的点（R1：mapper 实例名与 HIDL 4.0 并存）**，不裁决就上机有 `BAD_BUFFER` 风险。

设备当前在 **fastboot**（`<DEVICE-SERIAL>`），没有被本轮碰过。

---

## 1. 四条线最终状态

| 线 | 执行 | 仓库 / HEAD | 产物 | 结论 |
|---|---|---|---|---|
| **A 打包** | 封包 | `tb371fc-graphics-vendor` @ `ff2751a` | `images/vendor-graphics-v2.raw` | **镜像已出，fsck PASS** |
| **B 内核** | 核复 | `wt-a-nmi` / `exp/offline-a-nmi` @ `86a53ab` | `USB-DROP-RCA.md`（14.6 KB） | 「USB 掉线」**未被观测到** |
| **C 集成** | 构器 | `tb371fc-minigbm-a16` @ `e325170` | `build/INTEGRATION-CHECK.md` | **7/7 PASS，1 个高风险 R1** |
| **D 取证** | 证工 | `wt-d-evidence` @ `aa8c2b4` | USB 解析修复 + 独立 PnP 监控 | 采样失败根因已修 |

### A 线：test-081 候选镜像

| 项 | 值 |
|---|---|
| 文件 | `images/vendor-graphics-v2.raw` |
| 大小 | **537,067,520 B** |
| sha256 | `621a5f3ed935d25d75a5e76c816de0ed1b1adaef8fcb9350469080f6372f069c` |
| 基线 | `vendor-graphics-v1.raw`（test-077）`b87183fc…f0aa0` |
| 差异 | **added 3 / removed 0 / changed 0**（2787 → 2790 条目） |
| 读回校验 | **8/8 PASS**（五件哈希 + rc + sh + xml 的 mode/SELinux） |
| EROFS 完整性 | **`fsck.erofs` rc=0 PASS** |

新增的三个文件：

```
bin/tb371fc-autoconfig.sh          apply / verify 七项运行期修复
etc/init/tb371fc-autoconfig.rc     on post-fs-data -> apply, on boot -> verify
etc/permissions/tb371fc-no-fingerprint.xml
```

七项：`sys.use_memfd` / `pm.dexopt.first-boot=skip` / audio stub bind / lights 目录 bind /
PDB 回环 / fingerprint 覆盖 / `dmesg -n 4`。

钩子选 `on post-fs-data` 的理由（A 线读了 GSI 的 `init.rc` 实况）：
`late-init` 链是 `post-fs-data → zygote-start → early-boot → boot`，
**`zygote-start` 早于 `early-boot`**，所以「early-boot 挂配置」这条路本来就是错的。
`post-fs-data` 既早于 Zygote，又已挂 `/data`、属性服务可用。

### B 线：USB 掉线根因（重要结论，和直觉相反）

> **这批数据证明不了「USB 设备消失了」。**

- 主机侧 USB 采样 **1456/1456 全部失败**（`valid_samples=0`），整个运行期间主机对 USB 拓扑**一条有效观测都没有**
- 能确认的：内核 uptime **443.55 s 仍健康**，442.98 s 快照成功，**1.5 s 后 ADB 传输消失**，之后 6.5 分钟没回来
- 假说排序：**H1 主机侧 USB 链路丢失 ≈ H2 设备 dwc3/PHY 突发失效 > H4 内核卡死/复位 > H3 gadget 重配置 > H5 用户态拖垮 adbd**
- **H1/H2/H4 的区分全依赖同一份缺失数据**：一条不经 adbd、不经主机 PnP 的独立通道

### D 线：为什么之前 USB 采样全废

- 70 MB logcat / 21 MB kmsg 是**实时流不是积压**（`-T 500` 最多 0.3 MB）
- 带宽不是瓶颈：logcat 6.2 Mbit/s，占实测 280 Mbit/s 的 **2.2%**
- 采样失败根因：`pnputil` 解析写死英文标签 `Instance ID:`，中文 Windows 打的是 `实例 ID:` → 全部判无效
- 已修，另给独立 PnP 监控脚本

### C 线：集成验证 7/7 PASS，但带一个高风险

| # | 检查 | 结论 |
|---|---|---|
| 1 | 五件图形组件 SHA-256 | PASS（5/5） |
| 2 | ELF 依赖 + AIDL 版本 | PASS（附 R1） |
| 3 | init 服务定义与启动顺序 | PASS |
| 4 | RAM overlay 位置与命名空间 | PASS（本方案不用 RAM overlay） |
| 5 | PDB / Lights / Audio 依赖顺序 | PASS |
| 6 | recovery 镜像容量 | PASS（76.9%，余 24.3 MB） |
| 7 | 实体 UFS 只读 / Fastboot 回退 | PASS |

关键补充：**旧崩溃根因确实消失了** —— 新 allocator 对 `thread_store_get/set` 的引用数 **= 0**。
`libcutils.so` 遮挡实算：私有副本导出 119 个符号（不含 `thread_store_get`），而 allocator 实际只用到
`native_handle_{init,create,clone,close,delete}` 与 `property_get`，**全部存在**。

---

## 2. 上机前必须裁决的两件事

### R1（高）· mapper 实例名与 HIDL 4.0 并存

镜像里 `lib64/hw/mapper.minigbm.so` + native mapper 5.0 的 VINTF（`@5.0/minigbm`），
但**同一镜像里原厂 HIDL mapper 4.0 的 VINTF 还在**
（`android.hardware.graphics.mapper-impl-qti-display.xml`）。

GSI 的 sphal loader 可能优先用 HIDL 4.0 而不是 native 5.0，
那样 minigbm allocator 分配的 handle 会交给 qti mapper 去 map，**大概率 `BAD_BUFFER`**。

两个选项：

1. **改成默认实例**：文件改名 `mapper.default.so` + VINTF 改 `@5.0/default`，并移除 qti mapper 的 VINTF 声明
2. **保留现状**：上机后先 `lshal` / `logcat | grep mapper` 确认实际加载的是 `mapper.minigbm.so` 再继续

### R5 · 两个变量同时上机

077 vendor 本体也**还没真机验收过**，这次是「图形正确性」+「配置自动化」两个变量一起上。
如果要单变量，A 线留了 `TB371FC_GFX_OVERLAY` 分支（默认关）。

---

## 3. 上机步骤（裁决之后）

```
1. 断电进 fastboot
2. fastboot flash recovery_a <076/077 firststage.img>    # 不写 UFS、不碰固件分区
3. TF 卡 TB371FC-LOS23\ 放 vendor-graphics-v2.raw（脚本会读回校验 sha256）
4. 引导，走 handshake（等 handoff ready 后再等 6 秒发触发串）
5. 采集器先于启动就位，--seconds 拉到 1800 或跑到复位
```

**判据（按顺序）：**

1. `init.svc.vendor.graphics.allocator` = `running` 且不退出
2. `service list | grep IAllocator` 出现 `IAllocator/default`
3. `dumpsys SurfaceFlinger` 能找到服务（不再 `Can't find service`）
4. `service check activity` = found
5. 屏幕出内容 / `screencap` 非 0 字节

**回退：** TF 上保留 `vendor-074.raw` 与 `vendor-graphics-v1.raw`；
回退 = 重刷 076 recovery + 选 `vendor-074.raw`。

---

## 4. 可直接粘给网页 GPT 的交接

```
test-081 四条离线线已全部收口，设备在 fastboot，未被碰过。

【A 打包】候选镜像已出并通过 fsck：
  vendor-graphics-v2.raw  537,067,520 B
  sha256 621a5f3ed935d25d75a5e76c816de0ed1b1adaef8fcb9350469080f6372f069c
  相对 test-077 基线只加 3 个文件（autoconfig.sh / .rc / no-fingerprint.xml），删 0 改 0
  8/8 读回校验 PASS，fsck.erofs rc=0 PASS
  七项运行期修复全部固化在 on post-fs-data（早于 zygote-start）。

【C 集成】独立解包重算，7/7 PASS：
  五件哈希一致；新 allocator 对 thread_store_get/set 引用数 = 0（旧崩溃根因确认消失）；
  init 顺序正确；recovery 76.9% 有余量；UFS 只读与回退路径完整。
  但带一个高风险 R1：镜像里原生 HIDL mapper 4.0 的 VINTF 还在，
  GSI 可能绑定 qti mapper 而不是 mapper.minigbm.so，导致 BAD_BUFFER。

【B 内核】前一轮「USB 掉线」这个结论站不住：
  主机侧 USB 采样 1456/1456 全部失败（valid_samples=0），全程没有一条有效拓扑观测。
  能确认的只有：内核 uptime 443.55 s 健康 -> 1.5 s 后 ADB 传输消失 -> 6.5 分钟未回。
  假说 H1 主机链路丢失 ≈ H2 dwc3/PHY 失效 > H4 内核卡死/复位 > H3 gadget 重配置 > H5 用户态。
  三者区分依赖一条不经 adbd、不经主机 PnP 的独立通道。

【D 取证】USB 采样失败根因找到：pnputil 解析写死英文 "Instance ID:"，中文系统输出 "实例 ID:"。
  已修并加独立 PnP 监控。另确认 70 MB logcat 是实时流不是积压，带宽只占 2.2%。

【需要你裁决】
1. R1 怎么处理：改成 mapper.default.so + 移除 qti mapper 的 VINTF（改动镜像，需重打），
   还是保留现状、上机后先用 lshal 确认实际加载对象？
2. 这次是「图形正确性 + 配置自动化」两个变量同时上（077 vendor 本身也未真机验收）。
   要不要先单变量（076 vendor + TB371FC_GFX_OVERLAY 关）？
3. 采集窗口：拉到 1800 s 还是跑到复位为止？
```

---

## 5. 证据路径

- A：`tb371fc-graphics-vendor/evidence/20261130T122320Z-v2/`（build-v2.log、image.sha256、image-diff.txt、target-files.tsv、fsck-v2.log）
- C：`tb371fc-minigbm-a16/build/INTEGRATION-CHECK.md` + 五个 verify log + `verify-081-release.sh`
- B：`wt-a-nmi/USB-DROP-RCA.md`
- D：`wt-d-evidence` 的 USB 解析修复与 PnP 监控脚本
