# 2026-11-29 · test-071 开源 Composer 真机启动探针

## 离线构建

- `drm_hwcomposer` 使用 AOSP `android-16.0.0_r3` 的提交 `91a1f4f5a609f4824ea837228a6067b52315c150`。同标签 `hardware/interfaces` 提交为 `0e2b43377d19eeaa4b9dd5d3eb0f51de4f9d2e02`。
- 沿用该 Composer 源树 Dockerfile 固定的 AOSPless 工具包做独立 Meson 构建。工具包内 Composer v3 头文件与源码要求的 v4 接口不匹配。使用校验过 Google 发布清单的 SDK 36 Linux `aidl`，从官方冻结定义生成 Composer v4、graphics common v6、hardware common v2 和 DRM common v1 NDK 头文件。AIDL 共享库取自校验过的 SDK 36 vendor，Binder 和 Binder NDK 链接输入来自真机所用 GSI。
- Clang 21 交叉编译得到 ARM64 ELF、init RC 和 VINTF fragment。ELF 为 2,870,752 字节，SHA-256 为 `19b34bd86496c626136ab7e1dec20fac18d7a269f81bccfffe79761c34ac817e`。产物目录为本机 `outputs/tb371fc-linux618-android16/local-test-071-open-composer-build/`。该 ELF 用于启动诊断，产品构建需锁定配套 allocator、Mapper 和 EGL 输入。

## 镜像

复用已校验的 test-064 镜像，保留主线 DRM 名称 `msm` 和单次天马初始化。镜像为 80,592,896 字节，SHA-256 为 `b2c1f4290030ea8234f085ff83df8233fd10e2d469580833349168ea884d5171`。仅刷同机 `recovery_a`。经认证 ADB 将探针和私有对照库写进 RAM-backed `/data/local/tmp/`，设备端校验九个文件均通过。TF 卡和实体存储继续只读。

## 真机结果

- Android 16 认证 ADB、天马 DSI connector `connected` 和 `2944x1840` 复测通过。系统图形服务继续重启，`sys.boot_completed` 为空。
- 默认 `linker64 --list` 通过。Composer v4、Binder NDK、libdrm 和 libui 由现有 GSI 的 `/system/lib64` 加载。以 RAM 私有库目录运行的对照也通过。两者均为 ADB shell 下的 RAM 路径探针，实际 vendor init 链接命名空间待验收。
- 开源进程进入 `main()`，尝试注册 `android.hardware.graphics.composer3.IComposer/default`。servicemanager 拒绝注册，明确记录当前 VINTF 缺少该实例。现有 vendor 声明原厂 `android.hardware.graphics.composer@2.4::IComposer/default`。开源栈的实际合成、桌面和触控仍待验收。
- 取证后通过 ADB 回 `<DEVICE-SERIAL>`、`spinel`、A 槽的 Bootloader Fastboot。064 镜像留在 `recovery_a`，同机回退备份仍在主机。

下轮在独立测试 vendor 加入 Composer v4 的 VINTF 与 init 配置，停用原厂 Composer，实测注册、进程身份和实际链接命名空间。随后接入匹配的分配器、Mapper 和 EGL，检查 SurfaceFlinger、桌面和物理屏。

[启动记录、链接器输出和哈希](../../evidence/los23/local-test-071-open-composer/)
