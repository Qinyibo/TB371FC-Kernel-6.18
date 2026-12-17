# TB371FC (Snapdragon 870 / 8GB / UFS 3.1) Linux 6.18.65 + AOSP 17 QPR2 极限内存优化手册

- **目标硬件**：Snapdragon 870 (SM8250-AC) + **8GB LPDDR5** + **UFS 3.1**
- **内核与系统**：Linux 6.18.65 + AOSP 17 QPR2 (SDK 37.2)
- **核心目标**：充分利用 6.18.65 现代 MM 能力与 UFS 3.1 带宽，让 8GB 物理内存达到接近 10–12GB 的后台保活与流畅度，同时严控闪存写入损耗。

---

## 1. 推荐 `defconfig` 核对清单（Linux 6.18.65）

```kconfig
# 1) 多代 LRU（必开）
CONFIG_LRU_GEN=y
CONFIG_LRU_GEN_ENABLED=y

# 2) DAMON 主动冷页回收（6.18 原生自带，Android 17 GKI 已默认开启 CONFIG_DAMON）
CONFIG_DAMON=y
CONFIG_DAMON_PADDR=y
CONFIG_DAMON_SYSFS=y
CONFIG_DAMON_RECLAIM=y

# 3) ZRAM 多级压缩（lz4 热压 -> zstd 冷重压）与生命周期追踪
CONFIG_ZRAM=y
CONFIG_ZRAM_MULTI_COMP=y
CONFIG_ZRAM_TRACK_ENTRY_ACTIME=y
CONFIG_ZRAM_WRITEBACK=y
CONFIG_CRYPTO_LZ4=y
CONFIG_CRYPTO_ZSTD=y

# 4) Android 17 cgroup v2 Memory Limiter + 冻结器 + EROFS + BTF 遥测
CONFIG_MEMCG=y
CONFIG_CGROUP_FREEZER=y
CONFIG_CACHED_APPS_FREEZER=y
CONFIG_EROFS_FS=y
CONFIG_DEBUG_INFO_BTF=y
CONFIG_BPF_SYSCALL=y
CONFIG_DM_DEFAULT_KEY=y

# 5) 坚持 4KB 基页 + 小粒度 mTHP（严禁在 8GB 上切 16KB 基页）
CONFIG_ARM64_4K_PAGES=y
CONFIG_TRANSPARENT_HUGEPAGE=y
CONFIG_TRANSPARENT_HUGEPAGE_MADVISE=y

# 6) Phase B 可选（从 android17-6.18 ACK cherry-pick，用于 QPR2 进程级 ZRAM 回写）
# CONFIG_ZRAM_ANDROID_IOCTL=y
```

---

## 2. 分阶段落地路线

### Phase A：零分区改动、立竿见影（首轮 AOSP 17 QPR2 稳定后直接开）

1. **开启 MGLRU + 合理 `swappiness`**
   - 确保 `/sys/kernel/mm/lru_gen/enabled` 为非零（推荐 `0x0007`）。
   - 在 MGLRU + `lz4/zstd` ZRAM 体系下，**不要**把 `vm.swappiness` 调低（如 0–30），推荐保持 **`100`–`160`**，让冷匿名页优先进 ZRAM，保护代码/资源 File Page Cache 减少切回 App 时的闪存读卡顿。
2. **启用 `mmd` 托管 ZRAM 两级压缩（`lz4` 热压 -> `zstd` 冷重压）**
   - 在 `vendor.prop` / `product.prop` 中配置：
     ```properties
     mmd.zram.enabled=true
     mmd.zram.size=75%
     mmd.zram.comp_algorithm=lz4
     mmd.zram.recompression.enabled=true
     mmd.zram.recompression.backoff_seconds=1800
     mmd.zram.recompression.min_idle_seconds=3600
     mmd.zram.recompression.max_idle_seconds=10800
     mmd.zram.recompression.threshold_bytes=1024
     ```
   - 效果：前台换出走 `lz4` 保低延迟，后台冷页由 `mmd` 自动用 `zstd` 重压，零闪存损耗额外腾出 25%–30% 等效 RAM。
3. **开启 `DAMON_RECLAIM` 轻度主动冷页回收**
   - 通过 `init` 启动脚本在 `sys.boot_completed=1` 后下发（先温和测试，避免过度激进）：
     ```sh
     echo 120000000 > /sys/module/damon_reclaim/parameters/min_age        # 120s 未访问视为冷页
     echo 10        > /sys/module/damon_reclaim/parameters/quota_ms       # 单窗口最多耗 10ms CPU
     echo 134217728 > /sys/module/damon_reclaim/parameters/quota_sz       # 单窗口最多回收 128MiB
     echo Y         > /sys/module/damon_reclaim/parameters/autotune_monitoring_intervals
     echo Y         > /sys/module/damon_reclaim/parameters/enabled
     ```
   - 目标：在 PSI 压力拉爆、触发 `lmkd` 暴力杀进程之前，平滑把冷页压入 ZRAM。
4. **开启 16KB / 64KB 小粒度 mTHP（配合 6.18 Swap 聚类优化）**
   - 仅对 `16kB` 和 `64kB` 开启 `madvise`（关闭或保持 `2048kB` 为 `never`/`madvise` 以防碎片膨胀）：
     ```sh
     echo madvise > /sys/kernel/mm/transparent_hugepage/hugepages-16kB/enabled
     echo madvise > /sys/kernel/mm/transparent_hugepage/hugepages-64kB/enabled
     echo never   > /sys/kernel/mm/transparent_hugepage/hugepages-2048kB/enabled
     ```

### Phase B：吃满 UFS 3.1 + Android 17 QPR2 进程级 ZRAM 压缩直写

1. 从官方 `android17-6.18` ACK cherry-pick `CONFIG_ZRAM_ANDROID_IOCTL`（提供 `ZRAM_ANDROID_IOC_PROCESS_RANGE_WRITEBACK` / `PREFETCH`）。
2. 在 UFS 3.1 动态分区中划出 **2GB–4GB 独立分区**（例如 `userdata_exp.zram`），通过 `dm-default-key` 映射并配置：
   ```properties
   mmd.zram.writeback.enabled=true
   mmd.zram.writeback.partition_name=userdata_exp.zram
   ```
   并在 `tools/aosp17-qpr2/overlays/frameworks/base/core/res/res/values/config.xml` 取消注释 `config_zramWritebackPerProcessForceEnabled` 块。
3. **硬性禁令**：生产环境**严禁使用 `/data` 下的 loopback 文件**做 writeback backing，否则会触发队列深度 1 串行 I/O 阻塞前台缺页与 ANR。

### Phase C：2026 前沿内核补丁精选（按需回移至 6.18.65）

1. **HONOR（荣耀）Gao Xiang ZRAM LZ4 字典“模板流复用”补丁（2026-03）**
   - 避免每次压缩重复执行 `LZ4_loadDict()`，字典压缩提速 **>50%**；配合针对 Android 匿名页预训练的通用字典，可用 `lz4` 级延迟换取接近 `zstd` 的压缩率。
2. **Google ChromeOS 团队 ZRAM 读写流解耦重构（2026-10）**
   - 将 per-CPU 压缩流拆分为独立的 Read（解压）与 Write（压缩）流，消除可抢占内核下前台缺页解压被后台压缩锁死的优先级反转掉帧，并节省每核辅助流内存。
3. **新编解码器 `seqlz` 评估（2026-11）**
   - 面向手机/桌面 ZRAM 负载设计：`seqlz-2` 比 `lz4` 少占 28% 内存仅多 13% 耗时，`seqlz-3` 比 `zstd 3` 更小且 swap-in 快 36%（参考：`https://github.com/martinus/seqlz`）。
4. **QPR2 eBPF 内核遥测闭环调优**
   - 借助 `/sys/fs/bpf/kernelstats/` 的 `KswapdLatency`、`DirectReclaimLatency`、`CompactionDuration` 与 `ZramWritebackEvent`（atom 1202）量化评估每次调参前后的真实延迟变化。

---

## 3. 8GB 机型明确避坑（不要做 / 不适用）

- **不要切 16KB 基页（`CONFIG_ARM64_16K_PAGES`）**：会多消耗约 5%–9% 物理内存（约 400–700MB），属于 12GB/16GB 机型的空间换时间，8GB 上是明显负优化。
- **不要开 KSM（同页合并）**：后台扫描极耗 870 CPU 与电量，收益远不如 `lz4 -> zstd` 二次重压。
- **不要强追硬件绑定型服务器黑科技**：例如 Meta 2026-10 发布的 **CRAM（Compressed RAM）** 需专用内存压缩硬件卸载（PCIe/CXL），Linux 6.18 的 **`dm-pcache`** 面向 PMEM/CXL-DAX，均不适用于骁龙 870 LPDDR5。
- **端侧跑本地 LLM 的正确姿势**：870 + Mesa Turnip Vulkan 适合跑 3B–4B Q4 + KV-Cache 量化 + UFS `mmap`，**切勿指望用 ZRAM/Swap 硬塞 7B+ 模型**（逐 token 全权重循环访问一旦进 Swap 会直接卡死）。

---

## 4. 参考链接

- [Linux 6.18 Release Notes (KernelNewbies)](https://kernelnewbies.org/Linux_6.18)
- [The Many Memory Management Improvements In Linux 6.18 (Phoronix)](https://www.phoronix.com/news/Linux-6.18-MM)
- [DAMON-based Reclamation (`DAMON_RECLAIM`)](https://docs.kernel.org/admin-guide/mm/damon/reclaim.html)
- [Android 17 Stopped Waiting for Memory Pressure](https://blog.logcat.ai/2026/06/24/android-17-stopped-waiting-for-memory-pressure/)
- [Android 17 Memory Management Daemon (`mmd`)](https://source.android.com/docs/core/perf/mmd)
- [Android 17 QPR2 Per-process ZRAM Writeback](https://source.android.com/docs/core/perf/zram-writeback)
- [Android 17 Memory Limiter](https://source.android.com/docs/core/perf/memory-limiter)
- [HONOR ZRAM LZ4 Dictionary Template Stream (+50% Speed)](https://note.com/joho_no_todai/n/nf877e3d4342e?hl=en)
- [Google ZRAM Read/Write Stream Decoupling Rework (Oct 2026)](https://www.phoronix.com/news/Linux-ZRAM-Rework-Savings)
- [seqlz ZRAM Codec Benchmarks (Nov 2026)](https://github.com/martinus/seqlz/blob/main/README.md)
- [Meta CRAM (Hardware-Offloaded Compressed RAM, LPC 2026)](https://www.phoronix.com/news/Linux-CRAM-Compressed-RAM)
