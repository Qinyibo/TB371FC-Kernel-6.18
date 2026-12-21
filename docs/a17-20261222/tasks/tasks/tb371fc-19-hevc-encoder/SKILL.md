---
name: tb371fc-19-hevc-encoder
description: 用于 TB371FC AOSP 17 的 HEVC Main 硬件编码接入。仅在推进或复核 19 时使用。
---

# 19 · HEVC Main 硬件编码接入

## 交接时的证据

独立进程曾通过 1080p 与 2160p 编解码，实机正式服务仍只有 AVC 硬编。已合成隔离源码。

## 第一项动作

核实 MediaCodec 对组件的发现、配置、CSD 与缓冲分配，做源补丁和范围一致的 XML，禁止只改 XML。

## 验收与停止

普通 MediaCodec 客户端实际选硬编组件，1080p 和 2160p 回解，核 PTS、EOS、像素和 AVC 回归，超范围明确拒绝。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [V4L2ComponentStore.cpp](../../round1/v4l2/v4l2/V4L2ComponentStore.cpp)
- [README.md](../../TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc/venus/README.md)
- [media_codecs_c2.xml](../../TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc/venus/media_codecs_c2.xml)
- [venus-issue.md](../../handoff-20261219/review-1216/venus-issue.md)
- [media.md](../../guides/media.md)
