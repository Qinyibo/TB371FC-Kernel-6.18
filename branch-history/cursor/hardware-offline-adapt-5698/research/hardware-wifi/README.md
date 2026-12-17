# 研究线 A · QCA6390 Wi-Fi

目标：在 ACK 6.18.65 + LineageOS 23 桌面基线上恢复 QCA6390 的 Android 使用能力。本目录不改成功镜像，只给出可单变量回退的候选。

基线见 `research/BASELINE.md`：`review/offline-round1` @ `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05`。

## 先读什么

1. `EVIDENCE.md`：哪些是这台机器上已经发生过的事。
2. `ROOT-CAUSE.md`：故障树 A–G，以及现在最像哪一层。
3. `CODEX-HANDOFF.md`：上机顺序。先跑 `scripts/classify-wifi.sh`，再决定要不要编带 QCA6390 的独立 recovery。

## 候选状态

| 候选 | 状态 |
|---|---|
| `PATCHSET/sm8250-lenovo-tb371fc-qca6390.dtsi` | 静态检查通过（dtc）。历史真机：Linux 6.18.64 扫描成功。ACK 6.18.65 真机待验收 |
| `PATCHSET/0001-...patch` | 静态检查通过（夹具 dry-run）。编译通过：否。真机待验收 |
| Android HAL / wpa_supplicant 改动 | 未写。当前没有桌面镜像的分类日志，不允许先改设置或 HAL |

## 明确不做

- 不因为系统设置里 Wi-Fi 开关打不开就改内核。
- 不关 IOMMU，不改 SID。
- 不把其它骁龙 870 的 PCIe GPIO 抄进来。本 dtsi 的 GPIO20 来自本机已扫描成功的那份描述。
- 不在本候选里启用蓝牙 UART。
- 不把 `board-2.bin` / `amss.bin` / `m3.bin` 提交进 git。
