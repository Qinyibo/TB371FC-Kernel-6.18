# W10-FINAL 复现、构建与实机验收参考

本目录保存 Antigravity（Gemini 会话 `37487d7c-c346-4d02-af34-43bcbcd80cd7`）在 2026-12-22 实际使用的脚本、构建日志与根因证据摘录，供协作者复盘或重放。所有脚本均为**当时原机运行快照的脱敏副本**：主机路径、设备序列号已替换为占位符（`<PROJECT_ROOT>`、`<ACK_BUILD_ROOT>`、`<BASE_OVERLAY_GRAPH>`、`<ANDROID_SDK>`、`<DEVICE_SERIAL>`），不能原样直接执行，需按本机环境替换；只用于离线参考，实机操作需机主授权。

## 1. 输入与前置条件

- **源码树**：ACK 6.18.65 已打板级补丁的构建树 `<ACK_BUILD_ROOT>/build/src`（与 `aosp17/kernel/unified/README.md` 的 `SRC` 同源）；基线 overlay 图 `<BASE_OVERLAY_GRAPH>`（Antigravity 隔离构建用 lowerdir: `<BASE_OVERLAY_GRAPH>/upper:<ACK_BUILD_ROOT>`，每次构建复制到新的 `/var/tmp/w10final-*`，不修改原树）。
- **内核补丁**（按顺序叠加）：
  1. `patches/0011-dpu-kms-w07-clean.patch` → `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c`
  2. `patches/0012-msm-mdss-w10-halt-fw-scanout.patch` → `drivers/gpu/drm/msm/msm_mdss.c`
- **配置锁定**：`out/.config` SHA-256 `9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3`；`out/Module.symvers` SHA-256 `a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70`；编译后核对二者未变，且 `llvm-nm out/vmlinux` 不得含 `w09p_|w09e_|w09c_|w08_dump_fail|w08_write_sde54` 等诊断符号。
- **工具链/主机**：LLVM/clang r596125、pahole 1.22（`PAHOLE_FLAGS=--btf_gen_floats -j1`）、GNU make、kmod、`llvm-readelf`/`llvm-nm`、`patch`、Python 3；`build-01a291a2-r2/host/mkbootimg.py` 与 `boot_read`/`boot_pack` 用于封包；adb/fastboot 仅验收脚本使用。
- **base boot**：`hang-diag/w10final` 的 `pack_w10_final.py` 以 `boot-K2-W07-DPUFIX-03a01ab6.img`（SHA-256 `03a01ab6e813ede925adc829d7d016c4c6afd8d6a8052022ce9bb4517c7fa644`）为封装基底，仅用新 `Image.gz` 替换内核。

## 2. 脚本说明

| 脚本 | 作用 |
| --- | --- |
| `scripts/build_w10_final.sh` | 在隔离 overlay 树中打 `0011`（直接 `patch`）与 `0012`（脚本内嵌同样修改并生成 standalone diff），chroot 编译 `drivers/gpu/drm/msm/msm_mdss.o`、`dpu_kms.o`、`Image.gz`，校验 `.config`/`Module.symvers` 与无诊断符号，输出 `kbuild.log`、`build-id`、`Image.gz`、`msm-mdss-w10-halt-fw-scanout.patch` |
| `scripts/pack_w10_final.py` | 用 `build-01a291a2-r2/host/mkbootimg.py` 重新封装 boot，断言 header v2、cmd1≤511 B、cmd2 为空；输出 `boot-W10-FINAL-<sha前8>.img` 并打印长度/哈希/头字段 |
| `scripts/build_w09_halt_early.sh` + `pack_w09_halt_early.py` | W09-HALT-EARLY 对照候选的构建/封装（使用 W10 停扫逻辑早期版本；实机 30/30 通过，其逐轮 JSON 未单独导出，结果见收据与 BASELINE） |
| `scripts/build_w09_core_diag.sh` | W09-CORE-DIAG 诊断内核构建（根因定位用，带 `W09C[]`/`W09P_SNAP` 探针；**不是交付候选**） |
| `scripts/accept_w10_final.py` | 30 轮无值守 ACK→ACK 重启验收：adb reboot → 等 USB/ADB/`sys.boot_completed=1` → 比较 `boot_id` → 抓 dmesg 关键字与 bootreason → 30 轮后做 sde54/misc/boot_a 哈希与健康复核；结果写 `w10final-30boot.json`。使用前必须替换 `<ANDROID_SDK>` 与 `<DEVICE_SERIAL>` |

## 3. 构建日志与产物

- `logs/w10final-kbuild.log` / `logs/w10final-build-id.txt`：W10-FINAL 构建日志与 Build ID（`9b1677860049b6d4560802d38b4691e317d6c540`）。
- `logs/w09haltearly-kbuild.log` / `logs/w09haltearly-build-id.txt`：W09-HALT-EARLY 构建日志与 Build ID。
- `logs/w09corediag-excerpt.txt`：从 147 KB 全量 `w09corediag_r04.txt` 摘出的 194 行 `W09C[]`/`W09P_SNAP`/`msm_mdss`/`msm_dpu` 关键记录（已脱敏），可看到 `pll0_en`/`rcg_post` 269/363 us 正常而 `cbcr_post` 置位 `0x80000220 -> 0x221` 时 wr/rd 跳至 8800/9020 us、`t=1.948 s` 再次置位又恢复（下一条 cbcr_post 163/919 us）。

最终产物与验收见上级目录：`../w10-final-receipt.json`（boot 31,674,368 B / SHA-256 `4995f8c017aca93de8a30a7e6b76621f6ea130617ff8ddb6a7f69f79eeb60aae`）、`../w10final-30boot.json`（30/30 逐轮）、`../W10-FINAL-20261222.md`（交接）。

## 4. 协作者快速接手清单

1. **只想知道改了什么**：读 `../W10-FINAL-20261222.md` + 两份补丁（合计 ~8.5 KB）。
2. **想重放构建**：在 ACK 6.18.65 树应用 `0011`→`0012`，按 `scripts/build_w10_final.sh` 的 make 参数编译 `msm_mdss.o`/`dpu_kms.o`/`Image.gz`（脚本里的路径占位符替换为本机路径）；再用 `pack_w10_final.py` 封装；对比 `logs/w10final-build-id.txt` 与 `../w10-final-receipt.json` 的哈希。
3. **想复查根因**：看 `logs/w09corediag-excerpt.txt` 的 `W09C[4]/[5] cbcr_pre/cbcr_post` 行与 `../W10-FINAL-20261222.md` 的“根因”段。
4. **想实机验收**：按 `scripts/accept_w10_final.py` 的逻辑，先核对 `boot_a` 回读哈希与三分区基线（W10-FINAL + V18 + S04-SHADE47），准备 W02/W01/K2 回退件；替换序列号与 SDK 路径后运行（需机主授权）。当前验证覆盖 `ACK→ACK` 重启；TWRP `adb reboot` 后偶发无背光挂起仍属观察项。
5. **想并入正式统一构建**：将 `0011`/`0012` 接入 `aosp17/kernel/unified/` 的 `build.sh`/`src.id`/`code.sha256`/`sources.sha256`/`host.sha256` 清单，按 README 要求在不同深度两个新目录各做一次 clean build，确认 Image.gz/模块/boot 逐字节一致后再登记新哈希；本轮隔离构建输出尚未刷新这些锁定文件。

完整来源/字节/哈希见本目录 `INDEX.csv`。
