# TB371FC · 8 bpc DPU 抖动候选 01

**离线构建及回退文件验证完成，未刷入。** 此处不含刷写授权。当前平板仍是 ROLE03B、PHOTO25、MEDIA32。候选只改变内核在 DSI 报 8 bpc 时的原生 pingpong 抖动决策。没有变化的项目包括面板初始化、DSC、背光、刷新率、图形能力声明、DTB、整个 ramdisk、106 个启动模块、vendor、system。目标为高精度输入量化到 8 位时减少色带。尚无视觉改善、功耗或真 HDR 输出实测。

| 文件 | 字节数 | SHA-256 |
|---|---:|---|
| boot-dither-01.img | 31,666,176 | 473ce2a6ac18408b715db0b91cb4dcc9719c5fbc3ef249518720f3fc7ad0ac91 |
| ROLE03B-a9b5dd84.img | 31,666,176 | a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7 |
| PHOTO25，保持原样 | 110,546,944 | af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515 |
| MEDIA32，只读 | 1,330,266,112 | c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf |

## 现场和显示链

1. 机器开机参数指定 spinel Tianma NT36532。当前 DTB 的 compatible、DSI 绑定、加载模块和 ROLE03B 内的模块 Build ID 均已核对。旧 ACK out 中的同名模块 Build ID 是 038449f8…，与在机 c0518c2b… 不同。直接重打旧 out 会丢失板级实现。
2. 以当前内核 BTF 验证结构布局，解析在机同哈希模块中 Tianma 描述符的重定位。其 DSC 1.1 配置为 8 bpc，压缩后 8 bpp，slice 736 × 20，图像 2944 × 1840。时序计算得到 144、120、60 Hz。DSI debugfs 的 Maximum 为 8，读取的是与 DPU 源码相同的 display_info.bpc 字段。采样时息屏，连接器 connected、disabled，未观测到本次 modeset 的函数参数或硬件写入。
3. DTBO A 全量 SHA-256 与本机备份一致。实际选中索引 2 只有控制节点，另 13 个条目的同名面板定义给出 24 bpp、DSC 1.1、8 bpc、压缩 8 bpp 和 hdr-enabled。按[高通面板绑定说明](https://android.googlesource.com/kernel/msm.git/+/5bf0584aba453baf52fc8ee1013d4b5717771290/Documentation/devicetree/bindings/display/msm/mdss-dsi-panel.txt)，参考亮度为 420 和 0.323 cd/m²，白、红、绿、蓝色度坐标依次为 (0.29, 0.31)、(0.64, 0.34)、(0.31, 0.60)、(0.16, 0.06)。这些字段没有作为实测亮度、色域或 HWC 能力上报。
4. 实测 EDID 长度 0，HWC wideColorGamut、HDR10、HDR10+、HLG、Dolby Vision 均为 false，metadata=0。SurfaceFlinger 只有 NATIVE，三档均报 SDR。历史 DRM 查询中 DSI 缺少 HDR_OUTPUT_METADATA、Colorspace 和 max bpc。原来 4/8 平面支持 P010、8/8 支持 RGB10 的数据来自旧基底，没有当作本次新测。当前图形服务的特定格式标志也不能代表实际视频直通。
5. [AOSP drm_hwcomposer 对照实现](https://android.googlesource.com/platform/external/drm_hwcomposer/+/5b367c5aa8b86ec15318b4399b5be3cf6426653b/hwc/HwcDisplay.cpp) 的 InitHdrSupported 在内部显示上检查持久 HDR、颜色管线、CRTC gamma、广色域、元数据及色彩空间等条件。本机相关属性未设置，参考实现默认关闭。ACK 6.18.65 的 dpu_crtc.c 用 drm_crtc_enable_color_mgmt(crtc, 0, true, 0)，此路径提供 CTM，没有 gamma LUT。SM8250 使用 sdm845_dspp_sblk，仅有 PCC。没有强开 .gc、改全局属性或伪造元数据。HWC 对照源码与实机未证实逐字节同源。
6. 本次未主动播放视频、音频。P010 解码、映射到 SDR、元数据到达及面板光学输出需要分开复测。8 位链路不能仅凭该位深排除所有 HDR 处理，但本机现在没有建立 HDR 直出证据。

## 复现与审计

先在文件所在目录运行 `python verify_pair.py ROLE03B-a9b5dd84.img boot-dither-01.img`。脚本只读。也已验证调换、截短、篡改内核、头部、ramdisk 和重复对照这 6 个反例都会被拒绝。空包重打与对照逐字节一致。候选内核 gzip 长度从 21,272,999 变为 21,271,503，页边界不变。头部仅内核长度和 v2 ID 有差异。模块明细、源码哈希、编译日志和 ARM64 汇编见证据包。

- 当前项目根为 E:\TB371FC-Repair-1219，证据目录为 live-1221-fc-r5\hdr23。ACK 工作树为救援 WSL 的 /root/ack-net.A9YKhA/build/src，out 与其并列，源码无 .git。已按文件、对象、配置、工具链、重建镜像、加载内核 ID 交叉验证。无法由一个 Git 提交重建全部本地基线。社区复现完整镜像还需要同源 ACK、配置、工具链和已验 ROLE03B。补丁、测试代码和实际构建命令已留存。
- 对照顺序为三份 TCPM 补丁、重编指定 DPU 对象、Image.gz 与 modules，再应用上游候选。原 Gemini 补丁 SHA-256 为 f718f89dcd56316ad398d5a93f5ab8332587c92a21e1a0c84451848550c8af7d。git apply --check、应用和反向检查返回 0。GNU patch 将占位全零 index 认成新建文件，首次作业返回 1。仅在 GNU patch 输入副本删掉这一行，随后逐字节比较原补丁的 git apply 输出。保留首次日志。实际变更只有 dpu_encoder.c 的 7 行。
- 由 make23.sh 固定 Android Clang r596125、pahole 1.22、时间戳、构建身份和路径，在私有挂载空间内使用 make -j12。四轮依次为对照、候选、反向撤销、再次应用。每轮 pahole 都报告 277 次 DW_TAG_label 未处理提示，构建退出 0。对照与回退重建得到相同的 Image.gz，候选与再次应用也一致。原始树和构建锁已复核释放。
- pack23.py 使用现有 AOSP mkbootimg/unpack_bootimg 和独立 v2/CPIO 校验，基于 ROLE03B 原件只替换内核。15 个 PHOTO25 模块与这次回读哈希逐一一致。共 6,903 条符号 CRC，模块加载顺序和 Build ID 校验通过。tcpm.ko 仍为 7dfb028088f8787a8ceb2390f3da3f20485efb68a2ca43a7ec878c56b39a317b。
- SM8250 DPU 6.0 挂接 setup_dither，六个 PP 使用相对偏移 0x30e0。DSI 在 atomic enable 和 runtime resume 调用，视频物理编码器清理会关闭。实编指令含两个 8 bpc 比较点。check_dither.py 在主机直接编译实际决策与位域函数，仅把写操作换成内存记录。两版各 512 组均符合预期。候选在 bpc=8 时应写 0xaa、静态矩阵 5d7f/91b3/6e4c/a280，再启用。关闭路径、6 bpc 和无回调场景均有对照。未直接读写硬件寄存器。

## 回退条件与命令

本轮未刷写，不需要在真机执行回退。以下仅供将来单独获准、已装本候选且需要恢复时使用。先重新读 MASTER.md 和 BASELINE.md，核同一原机实体直连、A 槽 active/successful、retry ≥4、已解锁、温度正常、供电稳定、电量 ≥10%、电压 ≥3650 mV，核精确镜像哈希和救援入口。在 bootloader Fastboot 中要求 product=spinel、is-userspace=no、current-slot=a、slot-unbootable:a=no、boot_a 容量 100663296。任何一项未通过均停止。不要重用旧专项许可。

```powershell
$fb = 'E:\android-sdk\platform-tools\fastboot.exe'
$image = 'E:\TB371FC-Repair-1219\live-01a293b9-r4\role03b\ROLE03B-a9b5dd84.img'
if ((Get-Item -LiteralPath $image).Length -ne 31666176 -or (Get-FileHash -LiteralPath $image).Hash -ne 'a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7') { throw 'ROLE03B mismatch' }
if ([string]::IsNullOrWhiteSpace($VerifiedSerial)) { throw 'Bind the verified original unit first' }
& $fb -s $VerifiedSerial flash boot_a $image
if ($LASTEXITCODE -ne 0) { throw 'Stop and preserve evidence' }
```

VerifiedSerial 必须来自本次复核的原机身份，不能只取列表第一台。人工核对唯一一次完整发送和写入结果后方可正常重启。不自动切槽或重刷。不碰 vendor、system、dtbo、B 槽等。异常保留至少 90 秒现场。重连后核同机双路、内核、服务、各分区精确长度回读及拔坞回连。

## 待实机验收

同亮度、刷新率、色彩模式和同一内容，对比 SDR 灰阶、色带、噪点、闪烁。另测 144 Hz、亮度阶跃、休眠恢复、拔坞回连、HDR10/HLG/SDR 切换。分别确认调用时 bpc、PP 回调及后续覆盖。PixelCopy 或截图位于面板量化之前，不能代替视觉或光学验收。
