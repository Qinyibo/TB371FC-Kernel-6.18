# Batch 3 板级补丁

审计锚点为 collab/integrate-618-batch3 的 b8ad652cc34fa69c8871e4264a6b0cfdd0085760。
下表左列为原始工作，箭头后为整合线对应改动。原分支提交不是该 HEAD 的直接祖先，不要顺序 cherry-pick 两套历史。
每组独立选择，组内按编号应用。check.sh 在临时目录执行 git apply --check 再应用，原输入只读。

| 组及来源 | 应用位置 | A17 集成风险与验收 |
|---|---|---|
| 01 3164acb → e9f626853 | 0001/2 在 linux-msm/hexagonrpc 3702396f，0003 在 RC19h vendor 根 | 只读 persist，SDSP 写临时 registry。排除 tb371fc-sensors-coldboot.sh 和旧启动项，RC19h 已无该脚本。验证 vendor init 执行域、registry 权限、Hall 进程域、41 路上报和冷启动耗时。9ms 仅为协作者结果。 |
| 02 2963934 / be14b59 / 37964c8 → bc2bc171b 整合 | 0001 仅适用含旧 OMX 的 manifest 源树，RC19h 已无该块。0002 在设备树根，沿用 venus/ 服务 | 提取时按 exclude-vendor.txt 排除旧 OMX、QTI C2、encoder XML 和旧实例。应用后在产品继承 device/lenovo/tb371fc/venus/venus.mk。64 位 AIDL IComponentStore/default 唯一，核对 seccomp、VINTF、V4L2 节点和 AVC/HEVC 解码。未声明编码。 |
| 03 a596f87 / edcbb6d / 233fd5a → d6e76299b / 489ace40a / 86c12d765 | 0001 增加内核 DTS，0002 在 batch3 工具树 | 先查旧 /soc@0/goodix_fp，已有时替换为单一节点。GPIO 23/85。依赖 QSEE compat、SCM、签名 TA、认证令牌链。保留 063c1cb / b8ad652c 的 heap 27/19 保护，不能由模块编过推断指纹解锁可用。 |
| 04 ea56983 / bb20623 / e80ef1d / ca4cab3 / 6b56e08 → 66580383b / cf6a7eaf0 / bc15d5fd5 / d61767708 / 7f1c82f08 | 0001 为内核 DTS，0002 在 batch3 工具树，0003 为内核配置 | 静态 CCI 匹配取代运行时 DT 注入。S5K4H7、GT9772、HI1339、PM8150L 需要实测供电、时钟、对焦和闪灯限流。未启用闭源 CamX。 |

03/04 在板级 DTS 引用各自新增 dtsi，驱动依赖 batch3 的 tools 源码。相同 regulator 只保留一个定义。
不引入相机 LD_PRELOAD、强制 RGB 属性或 d971860 → c3441e58e 的 CrOS Gralloc0 perform() 适配。
先用 A17 Mapper 验证 YUV plane/stride、buffer 导入和 fence。已证明只能调用旧 perform 的消费者须单独移植。

## 离线复核

将 AOSP out/host/linux-x86/bin 加入 PATH。指定 HEXAGON_SRC、BATCH3_SRC 为上述仓库，
RC19_VENDOR 指向解包 vendor，MEDIA_SRC 指向带旧 etc/vintf/manifest.xml 的只读输入，
BASE_DTB 指向不含这两组新节点的 board-ufs.dtb，执行 bash check.sh。
检查脚本不构建 Android 服务。原 DTB 反编译再编译存在历史警告，按同一工具生成的基线比较新增项。
