# TB371FC 原生相机复现入口（Android 16 / ACK 6.18.65）

**先编译，不先刷机。** 这是针对实际 S5K4H7 后摄 + HI1339 前摄的源码交接，不是通用 ROM / 现成刷机包。推荐从本目录直接构建已有双摄 HAL，再用已有双摄工作基线做分层验证。全新内核树还需要板级媒体模块、正确设备树和相同 vendor；只换 HAL 不会让没注册的物理相机出现。

## 1. 最短路径：离线重建已测 HAL

```bash
git clone -b collab/camera-reproduction-20261206 https://github.com/Qinyibo/TB371FC-Kernel-Evolution.git
cd TB371FC-Kernel-Evolution
git clone https://github.com/Lw5959/xiaomi-elish-linux-6.18.git /tmp/tb371fc-elish-ref
git -C /tmp/tb371fc-elish-ref checkout --detach 4197f3f5f66ba486a5c8b65913c65fd582dddd01
export ANDROID_CXX=/absolute/path/to/ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android34-clang++
bash tools/camera/repro/rebuild.sh /tmp/tb371fc-elish-ref /absolute/path/to/target-vndk30-lib64 ./camera-out
```

- 在 Linux / WSL 使用 Bash、Python 3、Android NDK。VNDK 目录只需要同一目标系统的 ARM64 `libcamera_metadata.so` 与 `libcutils.so`；从有权限的本机系统/本地镜像提取。可在目标镜像 `apex` 内查找对应 VNDK 30 或使用同一构建的镜像展开结果，不用桌面同名库，不把库提交 Git。仓内 `repro/include` 提供已用的 mapper、minigbm handle、native handle 头文件；Elish 只取固定源码和许可证，不刷它的镜像。
- 优先用 `camera-dual-rear-color.qcom.so`：已包含前摄基线、后摄颜色及 no-hunt AF 路径。前摄单独基线用 `camera-front-baseline.qcom.so` 作 A/B。原实测 SHA-256：前摄 `fa9daadd41299654aba084342326da79be7fc3b1500972add5c9beabc24af4d3`，含后摄颜色 `acfce987698c253f4a9e47c8a498862061c412e5ac6dfb42412579aa97a024eb`。已用交接分支的构建入口离线重建，两个输出与原实测哈希逐字节相同。换编译器或 ABI 库时不保证字节一致；出现差异要记录，不冒认原产物。
- 重建脚本核对固定 upstream 源码、运行两组校色拟合，输出双方 HAL 和 SHA256SUMS。保留 `-static-libstdc++`、`-z global`、`--exclude-libs,ALL` 和 `camera.qcom.so` SONAME。
- 这版 HAL 使用 init 管理的原 Camera Provider 身份；源路径、正常 SELinux 域与 scoped import 缺一不可。已证方案是在**本地**原 provider 可执行文件加第一条 DT_NEEDED `/vendor/lib64/hw/camera.qcom.so`，并为该测试基线选择 `ro.hardware.camera=qcom`。需要在离线副本上比较 `readelf -d` 前后，不让临时 provider 冒充正式方案，也不分发原厂 ELF。详见 [HAL 失败复盘](hal/README.md)。已有可工作的集成基线不重复改 provider。

## 2. 源码、修复顺序与证据

| 阶段 | 症状、处理与检查 | 入口 |
|---|---|---|
| 后摄内核 | 先 CAMCC → CCI0 → S5K4H7 单点 ID → CAMSS → 后摄 RAW10。必须先出真实帧，不能用 Camera ID 数代替。 | [启动检查点](../../docs/CAMERA-DIRECT-BOOT-CHECKPOINTS.md) · [后摄驱动](kernel/s5k4h7/s5k4h7.c) · [板级暂存脚本](stage-tb371fc-rear-camss-dtb.py) |
| Android 预览 | Binder 返回后缓存 handle 的 FD 被关闭或重用。修在原 provider 的导入/释放边界，不在帧工作线程克隆坏 FD；明确的 YUV、JPEG、编码 Surface 继续用原有用法。Aperture 首帧曾让 RenderEngine 退出，仅对非编码的实现自选预览请求线性 XBGR8888。 | [HAL 过程与代码](hal/) |
| 前摄内核 | 独立 CCI1；LDO2 实际选择器 1.104 V，匹配板级证据。专用 CSIPHY1→CSID1→VFE1；混搭 CSID0→VFE1 枚举成功也会超时。先核对 stock，别在运行中反复卸载前摄模块。 | [HI1339 源码、DTS 和现场顺序](kernel/hi1339/) |
| 前摄全绿/偏色 | RAW10 4208×3120、stride 5264、GBRG、黑/白 64/1023；只修 Bayer 相位仍偏色，之后用中性样本 + 24 色统计校软件 ISP。保留图表统计，不共享原始照片。 | [前摄校色与真机证据](hi1339-rawcal/) · 提交 `43a1a2b` |
| 后摄 AF | GT9772、CCI0，**仅 DTBO index 2 经核对的 PMIC C / ldoc7 / 2.800 V**。早期 ldoa7 两次在 VAF enable 处重启，正确电压但错资源仍会重启；不要重跑。正确轨已做供电、DAC、对比度锁焦。 | [AF 源码及历次对照](rear-focus/) |
| 后摄偏色 | RAW10 3264×2448、stride 4080、GRBG。只改后摄；使用 24 色块、4 中性样本，共用照片/视频 ISP。 | [后摄校色和验证](s5k4h7-rawcal/) · 提交 `d235ee6` |
| 录像与保存 | 把 Camera2 编码、共享存储写入与 Gallery 解码分别验；Camera2 内存有 AVC 不代表 Aperture 已生成可播放文件。不要动四扬、充电、共享存储去掩盖相机问题。 | [录像探针](hal/tb371fc_camera_provider_video_probe.cpp) · [验收清单](repro/ACCEPTANCE.md) |

## 3. 仅在基线缺失时重建板级模块

```bash
# 完整构建产物目录，必须配套 Image/.config/Module.symvers，LLVM 与它一致。
PATH=/path/to/matching/kernel/clang/bin:$PATH \
  bash tools/camera/repro/build-kernel-modules.sh /path/to/kernel/out ./camera-modules
```

- 初始历史参考：四扬通过版 Git `a470c4e733838a8b3cf5b8f2bbf56b6fbf1bbc71`；V10 boot 原实测 SHA-256 `7c590153f7bf149bc44d4d5f05cb81c7a1a681c45f385a19f9f9e106c6bbf7c7`。二者不是同一镜像。前摄 `stage-hi1339-*.py` 只识别原指定 SHA，用于核对历史试验；不要移除断言后套在另一镜像上，v11/v12 非推荐镜像。
- 原调试版 6.18.65、Android clang r596125。CAMCC、CCI、CAMSS、媒体核心、V4L2 CCI/async/fwnode、videobuf2 DMA 等应来自同一 kernel build。对分开编译的媒体模块，提供同次 `KBUILD_EXTRA_SYMBOLS`。在候选 Image 与模块间核验 vermagic **和符号 CRC**；不要拿版本号相同的 .ko 混用。
- 板级版不确定则停在离线。若同型号用 GC08A3 而非本机识别到的 S5K4H7，不能套本 HAL/校色/电源。不要刷保护分区、改电压或复制跨板 DTBO；整包冷启动、SELinux enforcing、第三方长测与近远 AF 才能作为交付证据。目标机上任何写操作都须独立授权和回退方案。

## 4. 独立 Camera2 验收 APK（不安装）

```bash
export ANDROID_SDK_ROOT=/path/to/android-sdk
export ANDROID_BUILD_TOOLS="$ANDROID_SDK_ROOT/build-tools/35.0.0"
bash tools/camera/repro/build-smoke-apk.sh front /tmp/tb371fc-front.apk
bash tools/camera/repro/build-smoke-apk.sh rear /tmp/tb371fc-rear.apk
```

两个 APK 使用相同包名 `com.tb371fc.rawcalprobe`，每次用临时诊断密钥签名，依次测试并卸载上一版。结果和完整验收方法见 [验收清单](repro/ACCEPTANCE.md)。仓库只提交代码、设备树、聚合校色和脱敏摘要，不放 boot/vendor、个人照片或私有二进制。板级构建器已过 Shell 语法检查，设备树已过 dtc 编译；在接收方匹配内核树上仍需运行完整模块构建。hal/boot-media 内为历史归档，不是部署入口。
