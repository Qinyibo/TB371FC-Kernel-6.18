# #17 现场及候选

2026-12-21 03:25 +08:00。只读检测当前 ROLE03B、PHOTO25 和 MEDIA32。没有替换任何设备库，也没有启动图形应用。

## 已实测

inventory-1797793605.json 来自两路独立的 cmd gpu vkjson 和 vkprofiles 以及 gpuservice 的 Profiles ERROR 与 vkprofiles 标签。核心输出和所有逐项失败条件一致。加载器 1.4.0，物理设备 Turnip Adreno 650 1.3.359，Mesa 26.3.0-devel，178 个设备扩展。2021、2021 CPU only、2022 基线通过。应用和 SurfaceFlinger 映射了当前 Gallium，汽水音乐还映射了 Turnip。映射不代表特定帧选择了某个 API。

| Profile | 已确认不满足的条件数 | 说明 |
|---|---:|---|
| Android 15 minimums | 3 | 两个扩展和 8 位存储缓冲区访问 |
| Android 16 minimums | 8 | 含继承的 3 项。wideLines 关闭满足可选分支，其余两条调试警告不计入 |
| Android 17 requirements | 16 | 包括 2025 的两项、API 1.4.335、8 项扩展、4 项特性和片段着色器子组 |
| Android Vulkan Profile 2025 | 2 | 最佳拷贝起始和行距对齐都为 128 字节，要求至多 64 |

AOSP frameworks/native 593e3052380a5890d9c5fcefcda1e7275f6a2c01 的 vulkan/vkprofiles 实际检查和配置文件已对照。外部 Mesa 3881e3b53fbc3c8ffe3cc2e595f89014a8dca17d 的 tu_device.cc 将两个最优值写为 128。tu_clear_blit.cc 的 64 字节分支并不能证明 64 的性能与功耗最优，不改广告值。该源码与实装并未证明逐字节同源。

## 文件描述符

实装 libgallium_dri.so 的 os_same_file_description 只有 12 字节，指令为 cmp、csetm、ret。相同 fd 返回 0，不同编号恒为 -1，未设置 errno。即使内核 CONFIG_KCMP=y，也无法弥补用户空间没有发出查询。此前告警中的 EINVAL 不能据此归因内核。上游 Mesa 25.2.8 默认 Android 禁用 KCMP。ACK 的 fs/fcntl.c 对 F_DUPFD_QUERY 直接比较 struct file 身份。

mesa/0001-mesa-util-use-f-dupfd-query.patch 只回移上游 Linux 查询及其命令号定义。保留对旧内核的原行为。未启用 KCMP，未改变 seccomp。执行 Mesa 原始文件的 Linux 主机测试，每轮 8 种情况各 256 次，对照用原语义通过。要求正确识别文件描述时，对照失败 1792/2048，改后失败 0/2048。WSL 6.18.58.1 的结果不能代替 Android ACK 实测。

mesa/elf.json、symbols.json、recheck.log 证实 83 个导出及 8 库依赖集合与实装一致、16 KiB 对齐、无 RPATH，逆向和正向重建各自逐字节重现。原始源码库已按 SHA-256 核对。首份不含桌面入口的构建已排除。最终对照 c78cd8d2 和候选 cf0ed41c 均非实装 b820d0bd 的逐字节复刻。多出的 3 个 LIBC_36 强导入都在实机存在，三者均有同一弱 TLS 符号未绑定，不据此批准部署。禁止直接更换系统库。未写 vendor，无需回退。仅需撤销源码时执行 git apply -R --check 及 git apply -R，前提为补丁匹配。

## 下一步

DisplayProbe.apk 是本轮无权限独立测试包，签名、压缩包与 ELF 16 KiB 对齐均通过。0 测 GLES，1 测 Vulkan 上屏，2 和 3 对比 8 位及 10 位输入灰阶，4 加测起始偏移与行距的 4 种组合。PixelCopy 只取测试 SurfaceView，不能证明物理面板输出。未安装，待实机解锁静默后复查。DeepSeek 作业 dc55bd8d9c6313a912a477b8d7459fca 返回 OUTPUT_LIMIT，目录为空，未使用部分结果，拷贝测试由 Codex 独立完成。
