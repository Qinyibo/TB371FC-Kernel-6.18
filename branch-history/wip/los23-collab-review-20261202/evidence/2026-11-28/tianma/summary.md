# TB371FC device01 天马显示真机验收 · 2026-11-28

工作区源码基线 `73193d6ae3634d133242b605c21ac4bf006f31e2`，Linux Stable `fd7cfd39c88596fec816639ad83cbf3e9d316372`。在 `/hy-tmp/tb371fc-migration/runs/tianma-device01-73193d6` 用 Clang/LLD 21.1.8 构建上游完整 M2 天马档。用 `device01` 的 R108 运行时 FDT 及 iomem 审计出 7,154,642,944 B 可用 RAM。云端构建调整了 Linux/xfs 检查，并按单次打包设置 mkbootimg checkout 的 Git `safe.directory`。完整构建输出仍在云端，可供增量编译。

- 设备 `device01 / spinel / A 槽`。候选 `e8eacb7e3c8ba66a15ff9547fd4f4ada4a2d591d089e9ebabc77c9ad8a17e16d`，75,198,464 B，Fastboot 仅写入 `recovery_a`，发送和写入均为 `OKAY`。
- R108 在取得运行时报告后接受一次 handoff。第二阶段 `6.18.64-tb371fc-diag-m2+` 收齐 CDC 报告，CPU 0–7 在线，六个 UFS LUN，硬件看门狗已激活。从同次构建一次加载 KTZ8866 和 Tianma 面板模块。
- MSM 显示驱动绑定两个 DSI host 和两个 PHY，DRM 已连接，活动模式 `2944×1840 @ 120 Hz`，DPU 分配两块 DSC。XRGB8888 彩条写入及完整帧读回 SHA-256 一致，均为 `66e37912d7fb0fdbb90acf5d372376920919b43375b8ed5409e0cc35ec9ccec3`。
- 两颗 KTZ8866 的寄存器均读回亮度 511、1535，最终恢复到 128。以 CDC 指令正常返回 bootloader Fastboot，保留本次天马候选。用户现场确认有彩条和可见亮度变化，屏幕两半未分别记录。触控已单独完成后续验收。

关键证据在 `test-001/`，自动解析结果为 `display-result.json`，显示状态为 `display-after-pattern.log`，运行时诊断为 `stage2-report.log`，运行后设备核对为 `returned-fastboot.json`。候选与清单在 `candidate/`。
