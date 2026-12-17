# 本分支基线

| 项 | 值 |
|---|---|
| 成功基线分支 | `review/offline-round1` |
| 成功基线 SHA | `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05` |
| 提交说明 | `docs: confirm test-156 touch works after user verification` |
| 用户给出的参考提交 | `4023cdf0f9945cfa1c6371dd15dc096e68c6637a`（test-155 亮度修复与触控根因记录） |
| 本分支 | `cursor/hardware-offline-adapt-5698` |
| 分支起点 | 上面的成功基线 SHA，不是 `main` |

核对时间：2026-12-02。`git fetch origin --prune` 之后，`origin/review/offline-round1` 与本地一致，均为 `8f48f0a`。该提交包含 test-155（`4023cdf`）以及其后的 test-156 触控确认（`367fb67`、`8f48f0a`）。同日其它分支（`research/round2-*`、`wip/audio-live-20261202`、`exp/ack-postboot-bringup` 等）的合并基线都**不包含** `4023cdf`，不能当作 Android 成功基线。

本分支不覆盖成功基线，不改 `main`，不恢复 `mem=4608M` 以外的内存，不改触控驱动与触控设备树。

## 成功基线已经成立、不得回退的事实

- 阶段二为 ACK `6.18.65-tb371fc-android16-firststage`，经原厂 4.19 recovery kexec 交接。
- 真实 LineageOS 23 / TrebleDroid 桌面（test-154 `QuickstepLauncher`，test-155/156 复现到 `sys.boot_completed=1`）。
- 双 DSI、DPU、SurfaceFlinger、Adreno 650 基础显示已通。test-155 背光滑块已修复（`max_brightness=255` 线性映射到硬件 `0..2047`）。不要重做亮度映射。
- 当前用 `mem=4608M` 避开 `0x1d3418000` 附近硬锁死。不要在成功镜像上去掉这个参数。
- test-156：`nt36523_ts` 以 `drm_panel_follower` 在面板 prepare 后重载固件，用户确认触控可用。触控执行线不在本分支修改。

## 补丁状态用词

| 标记 | 含义 |
|---|---|
| 未测试 | 没有在本机做过语法、dtc 或编译检查 |
| 静态检查通过 | 补丁能在夹具上 dry-run，或 dtc/shellcheck/算术核对通过。不是内核编译，不是真机 |
| 编译通过 | 对 ACK 6.18.65 工作树实际编出 Image 或 `.ko`，并核对 vermagic。本离线环境没有该工作树，本分支**没有**此项 |
| 真机待验收 | 尚未在 TB371FC 当前成功镜像上验证 |
| 历史真机 | 只对点名的旧内核/旧镜像成立，不能写成 ACK 桌面基线已通过 |
