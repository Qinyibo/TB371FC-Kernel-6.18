> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# P0 打包前审计 · 同一份 Mapper 在三种加载上下文中的依赖可见性

只回答一个问题：已交付的 `mapper.minigbm.so`（以及与它相同的 18 项 `DT_NEEDED`，见 `build/needed.mapper.minigbm.so.txt` 与 `P0-HANDOFF.md` §2.1）在 SurfaceFlinger 内加载、在开源 Composer 内加载、以及 Allocator 独立启动时，五库是否「文件存在 / 进程能搜到 / 符号版本匹配」。

未打开固件，未接设备，未重编。`system.raw` 是 2.6G ext2 镜像，本轮只用 `debugfs stat/ls` 看元数据，没有挂载或展开。镜像内 `/linkerconfig` 目录为空，运行时 namespace 配置不在镜像里。

## 五种库的 `DT_NEEDED` 与文件存在

Mapper 与 Allocator 的 `needed.*.txt` 均列出：`libbinder.so`、`libhwbinder.so`、`libhidlbase.so`、`libui.so`、`libc++.so`（`needed.mapper.minigbm.so.txt` 第 3、5、12、13、17 行）。

| 库 | 072 vendor 树 | Android 16 GSI `system.raw`（`debugfs stat`） |
| --- | --- | --- |
| `libbinder.so` | **不存在**（`lib64/` 与 `lib64/tb371fc-graphics/` 均无） | 有：`/system/lib64/libbinder.so`，868568 B，`system_lib_file` |
| `libhwbinder.so` | 有：`lib64/libhwbinder.so` **10824 B**；`tb371fc-graphics/` 下无。另有 32 位 `lib/libhwbinder.so`，与 ARM64 Mapper 无关 | 有：`/system/lib64/libhwbinder.so` **35160 B**（与 vendor 那份大小不同） |
| `libhidlbase.so` | 有：`lib64/tb371fc-graphics/libhidlbase.so` **729072 B**；`lib64/` 根下无 | 有：`/system/lib64/libhidlbase.so` **729056 B**（与 vendor 私有副本相差 16 B，不是同一文件） |
| `libui.so` | 有：`lib64/tb371fc-graphics/libui.so` **461616 B**；`lib64/` 根下无 | 有：`/system/lib64/libui.so` **461616 B**（仅大小相同，无哈希对照） |
| `libc++.so` | 有：`lib64/tb371fc-graphics/libc++.so` **1049704 B**；另有 `lib64/tb371fc-soft-security/libc++.so`；`lib64/` 根下无 | 有：`/system/lib64/libc++.so` **1049704 B**（仅大小相同，无哈希对照） |

`closure.log` 的「缺口计数: 0」**不能**当作上述实文件的符号匹配：它把 `libbinder.so` 对到 `aospless/sdk36/lib64`，把 `libhwbinder.so` / `libhidlbase.so` 对到 `/root/opd2413_c35/vendor/lib64`（其中 `libhwbinder.so` 样本 35160 B，与 072 vendor 的 10824 B 不是同一份），把 `libc++.so` 对到 `libc++.vendor.so`（1083168 B，与 GSI/072 的 1049704 B 也不同）。

## 三种加载上下文 × 五库

「可搜索」只依据已有路径证据，不推断未见到的 namespace。072 `process-libraries.txt` 是开源 Composer 用到的 `/vendor/lib64/tb371fc-graphics/` 清单外加 `/system/lib64/libbinder_ndk.so`，不是完整 maps，也不是 SurfaceFlinger 或 Allocator 的 maps。Composer / Allocator 的 `setenv LD_LIBRARY_PATH /vendor/lib64/tb371fc-graphics` 分别写在 vendor `etc/init/hwc3-drm.rc` 第 9 行和 `P0-HANDOFF.md` §3.3 第 114 行。该 `setenv` **不会**作用于 SurfaceFlinger。Handoff §3 写明 sphal 加载 Mapper 时只搜 `/vendor/lib64/hw`（指 `mapper.minigbm.so` 自身落位）。vendor `etc/public.libraries.txt` 只有一组 QTI 库，不含这五库。GSI 镜像 `/linkerconfig` 为空。

| 库 | 存在 | SurfaceFlinger 加载 Mapper 时能否搜到 | 开源 Composer 加载 Mapper 时能否搜到 | Allocator 独立启动时能否搜到 | 符号和版本 |
| --- | --- | --- | --- | --- | --- |
| `libbinder.so` | 仅 GSI `/system/lib64`；072 vendor **无** | **待真机确认**。文件在系统分区，SF 作为系统进程有可能见到，但 072 没有 SF maps，sphal 是否允许 Mapper 绑到这份系统库未知。 | **待真机确认**。`LD_LIBRARY_PATH` 目录和 `process-libraries.txt` 都没有它；vendor 树也没有。 | **待真机确认**。与 Composer 相同：私有目录和 vendor 树都没有，只有 GSI 系统库。 | 无本树对照。不要用 `closure.log` 的 sdk36 样本声称匹配。 |
| `libhwbinder.so` | vendor `/vendor/lib64`（10824 B）+ GSI `/system/lib64`（35160 B） | **待真机确认**。两份大小不同，不知 SF/sphal 会绑哪一份。 | **待真机确认**。072 清单未列出；`LD_LIBRARY_PATH` 目录没有；默认 vendor 路径上有 10824 B 那份，是否被 namespace 搜到未知。 | **待真机确认**。与 Composer 相同，最可能先碰到 `/vendor/lib64` 的 10824 B 副本。 | **不能声称匹配**。072 vendor 与 GSI 大小不一致；closure 用的是 35160 B 的另一棵树。 |
| `libhidlbase.so` | vendor 私有目录 729072 B + GSI 729056 B | **待真机确认**。`/vendor/lib64` 根下没有，sphal 不会自动搜 `tb371fc-graphics`；能否改用 GSI 那份未知。 | **有路径证据（已映射）**：`process-libraries.txt` 第 23 行 `/vendor/lib64/tb371fc-graphics/libhidlbase.so`，且 Composer 已设 `LD_LIBRARY_PATH`。 | **有路径证据（未上机）**：Allocator rc 指向同一目录，该目录有文件。实际 namespace 是否遵守 `LD_LIBRARY_PATH` 仍 **待真机确认**。 | 不能声称匹配。Composer/Allocator 将用 729072 B，SF 若走系统库则是 729056 B。 |
| `libui.so` | vendor 私有目录 461616 B + GSI 461616 B | **待真机确认**。理由同 `libhidlbase.so`（根目录没有，只有私有目录与系统分区）。 | **有路径证据（已映射）**：`process-libraries.txt` 第 24 行。 | **有路径证据（未上机）**：同左，目录内有文件；namespace **待真机确认**。 | 仅大小相同，无哈希或动态符号对照，不声称匹配。 |
| `libc++.so` | vendor 私有目录 1049704 B + GSI 1049704 B；另有 `tb371fc-soft-security` 副本未纳入本表 | **待真机确认**。理由同上。 | **有路径证据（已映射）**：`process-libraries.txt` 第 18 行。 | **有路径证据（未上机）**：同左；namespace **待真机确认**。 | 仅大小相同，不声称匹配。closure 用的 `libc++.vendor.so`（1083168 B）不是这两份。 |

### 待真机确认时的最短取证命令（本轮不执行）

不要用 `adb shell linker64 --list /vendor/lib64/hw/mapper.minigbm.so` 代替下表：那是 shell 的默认 namespace，不是 SF / Composer / Allocator。镜像里没有现成 `ld.config`。各上下文一条：

- SurfaceFlinger：`grep -E 'libbinder.so$\|libhwbinder.so$\|libhidlbase.so$\|libui.so$\|libc\+\+.so$' /proc/$(pidof surfaceflinger)/maps`
- 开源 Composer：`grep -E 'libbinder.so$\|libhwbinder.so$\|libhidlbase.so$\|libui.so$\|libc\+\+.so$' /proc/$(pidof android.hardware.composer.hwc3-service.drm)/maps`
- Allocator：`grep -E 'libbinder.so$\|libhwbinder.so$\|libhidlbase.so$\|libui.so$\|libc\+\+.so$' /proc/$(pidof android.hardware.graphics.allocator-service.minigbm)/maps`

若还需要 namespace 原文：`cat /linkerconfig/ld.config.txt`（设备上生成，不在本次 `system.raw` 里）。

## 顺带两项

**交付配置仍残留 [2b] `libminigbm_gralloc_msm.so` 标签。** `delivery/artifacts/config/file_contexts.suggested` 第 23–27 行仍写着「mapper.minigbm.so 动态链接 libminigbm_gralloc_msm.so」，并建议 `/vendor/lib(64)?/libminigbm_gralloc_msm.so` 标 `same_process_hal_file`。这与本次产物不符：`needed.*.txt` 18 项没有该 SONAME，msm 后端已用 `-DDRV_MSM` 编进本体（`P0-HANDOFF.md` §3.4、§9 D-1）。Handoff 已声明打包时只取 §3.4 两行；但交付配置原文没有删掉 [2b]。

**旧 QTI Allocator 若并存，谁会 `onrestart restart surfaceflinger`：** 两边都会。072 vendor `etc/init/vendor.qti.hardware.display.allocator-service.rc` 第 6 行，服务名 `vendor.qti.hardware.display.allocator`；交付的 `allocator.minigbm.rc`（`P0-HANDOFF.md` §3.3 第 115 行）服务名 `vendor.graphics.allocator`，同样有这一句。任一服务重启都会拉 SurfaceFlinger。P0 计划暂留原厂 Allocator（Handoff §3.5）。

## 最多三条改动建议

1. **不要假设 `LD_LIBRARY_PATH=/vendor/lib64/tb371fc-graphics` 能帮助 SurfaceFlinger 里的 Mapper。** 该 `setenv` 只写在 Composer / Allocator 的 rc 里。`libui.so`、`libhidlbase.so`、`libc++.so` 在 072 vendor 的 `/vendor/lib64` 根下不存在。若 sphal 只按默认 vendor 路径搜依赖，SF 加载 Mapper 会找不到这三份私有副本。打包时要么把这三库（以及 Mapper 其余只在私有目录的 `DT_NEEDED`）放到 sphal 实际能搜到的路径，要么先用上面的 SF `maps` 命令确认它绑的是 GSI `/system/lib64` 那一份。
2. **不要在 `libbinder.so` 仍只存在于 GSI、且 `libhwbinder.so` 两份大小不一致时，把 `closure.log`「缺口 0」当成可打包依据。** Mapper/Allocator 都 `DT_NEEDED` `libbinder.so`，072 vendor 没有这份文件；vendor 进程能否使用 `/system/lib64/libbinder.so` 未证实。Allocator/Composer 若解析到 `/vendor/lib64/libhwbinder.so`（10824 B）而不是 GSI 的 35160 B，符号风险是实的。应在打包或刷入前，用三种上下文的 `maps` 看实际 inode/路径，而不是只跑 shell 下的 `linker64 --list`。
3. **追加 `file_contexts` 时不要带入 [2b]。** 交付 `file_contexts.suggested` 第 27 行仍在。同时，若按 §3.5 保留 QTI Allocator，就要接受两个 allocator 都会在重启时杀掉 SurfaceFlinger；这不是加载路径缺陷，但是并存时的行为，应在打包说明里写明，而不是只抄新 rc。

## 结论（会改变 P0 打包决定）

可以装两个二进制，但不能按「三种上下文都能看到同一组已匹配的依赖」来打包。最大缺口是：`libbinder.so` 不在 072 vendor 树，Composer/Allocator 的私有 `LD_LIBRARY_PATH` 也找不到它；而 SurfaceFlinger 又吃不到这条 `LD_LIBRARY_PATH`，其 Mapper 依赖搜索路径仍未证实。再加上 072 vendor 与 GSI 的 `libhwbinder.so`（10824 vs 35160）、`libhidlbase.so`（729072 vs 729056）不是同一文件，闭包报告不能当验收。建议先补齐「三上下文都能解析的依赖落位」（或拿到上述 `maps` 证据），再打 vendor 镜像；不要把 [2b] 打进 `vendor_file_contexts`。
