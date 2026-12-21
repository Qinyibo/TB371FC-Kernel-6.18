---
name: tb371fc-17-gpu
description: 用于 TB371FC AOSP 17 的 OpenGL ES 与 Vulkan 能力。仅在推进或复核 17 时使用。
---

# 17 · OpenGL ES 与 Vulkan 能力

## 交接时的证据

FD650、Mesa 25.2.8、GLES 3.2 有实测，Turnip 仍需完整边界数据。

## 第一项动作

分别查两套 loader 和实际进程加载库、扩展、格式与渲染正确性。

## 验收与停止

标准应用呈现与兼容测试通过，禁止伪报扩展或回退旧 KGSL。

若缺现场或授权，记录条件并挂起。实际状态和上次断点见 NEXT.ps1 显示的本题记录。每次只取一个必要证据，不遍历其他目录。

## 只在需要时读

- [graphics-issue.md](../../handoff-20261219/review-1216/graphics-issue.md)
- [ui.md](../../guides/ui.md)
