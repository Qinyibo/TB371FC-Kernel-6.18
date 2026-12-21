# 媒体 · 现有资产

1. 入口在 TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc/venus。当前服务 vendor.tb371fc_codec2，系统只发布 AVC 硬编与 AVC/HEVC 硬解。
2. round1/v4l2 是外部源码 3eabef81d95df571c075a6007e56d41e1bcc4f86 的 26 个相关文件副本，已依次应用 a17-v4l2.patch 和 P1V05/source/hevc-main.patch。禁止再叠一次。它不是完整 AOSP 树。将原补丁找回后须在干净树重放再比较。
3. HEVC Main 候选含注册、接口、CSD、V4L2 控制项。初读限制 128×128 至 3840×2160，最高 30fps、40000000 bit/s，以源码和硬件真实能力交集为准。不可照搬 AVC 120Mbps 或宣称 Main10 编码。确认 BufferPool2、GraphicBuffer、AIDL 和客户端配置失败传播。正式服务与 XML 须共同验证。
4. 现有音频破音和指纹机主已确认修复。MEDIA32 已验。不要把这几件重新开题。禁止无人发声。
