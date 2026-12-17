# 2026-11-27 · 真实 6.18 Image 的入口画面

v7 在 v6 的既有 Linux 6.18.64 Image 末尾增加一个入口跳板。Image 头部的第二条指令跳到追加代码，之后无条件跳回原 `primary_entry`（文件偏移 `0x38d40f0`）。跳板放在原 in-memory 末尾 `0x4580000` 之后，并将声明的装载长度增加一页，避开原内核正文和 BSS。仅在 EL1/EL2、MMU 关闭且为小端时写入 `0x9c000000` 起始的前 8 MiB，本机 FDT 已确认该地址是长 0x2300000 字节的 firmware splash 保留区。x0–x3 引导参数保持原值。

- v7 载体 SHA256 `e35fb38754d331882ca742d570a3858401fe6f8f66e8d2ca18f62082d344c17b`，从 v6 独立解包比较，变化限于第二阶段 Image 和对应校验和。跳板指令与交叉汇编结果逐字节一致。
- 真机确认 A 槽装载和交接触发，操作者看到紫色色块，证明执行到了完整 Image 的入口跳板。v7 在 150 秒观察期没有取得 6.18 CDC。USB 枚举变化不能替代画面证据。
- v8 载体 SHA256 `28dfe36ebc053b43c22dcb766cfe161a9778a49db7287ed7cdaad1ddf7da11ff`。在 v7 基础上，将原 `primary_entry` 末尾的分支（文件偏移 `0x38d4158`）改为经过青色跳板，再回到 `__primary_switch`（`0x38d4674`）。独立解包及分支解码已核验。若看到第二种颜色，说明 `__pi_create_init_idmap`、`init_kernel_el` 和 `__cpu_setup` 均已返回；该点在 `__enable_mmu` 之前。

复现使用 `scripts/repack-tb371fc-kexec-ram.py --entry-fb RUNTIME_DTB`；第二处标记另加 `--entry-fb-before-mmu`。原始真机记录保存在本机 `artifacts/2026-11-27/v7/` 与 `v8/`。

## 真机结果与 MMU 返回检查

v8 真机先闪过紫色，随后青色覆盖。确认原 6.18 `primary_entry` 执行完成并即将进入 `__primary_switch`，包括早期页表生成与 CPU 初始化。R108 日志确认触发已接受，主机在 150.088 秒内未取得完整的 6.18 CDC 报告。青色对应的执行位置在调用 `__enable_mmu` 之前。

[UniXNU 的 GOP Presenter](https://github.com/<HOSTUSER>/UniXNU-tb371fc/blob/e6eeb91a3971a43bad2de09154c0b8dba51a2551/package/Tb371fcDisplay/NativeGOPPresenter.cpp) 使用固件 scanout 输出画面。[RootLog](https://github.com/<HOSTUSER>/UniXNU-tb371fc/blob/e6eeb91a3971a43bad2de09154c0b8dba51a2551/package/RootLog/RootLog.h) 则依赖 XNU 控制台快照和已能访问的原生 UFS。v9 沿用前者复用固件画面的思路，直接在已验证的 splash 保留区显示第一条可读诊断。

v9 保留 v8 的紫色和青色标记。原 `__enable_mmu` 返回后，经过同一 identity-mapped 4 KiB 页中的跳板，保存原 SCTLR，短暂清除 M 位，画出黑底白字 `MMU ON`，回到同一页恢复 SCTLR 并继续原入口。字样在左右两半各画一次，写入范围完全落在已验证的前 8 MiB。仅这次诊断临时切换 MMU；后续定位以实际字样和日志为依据。

- 复现时在 v8 参数上加 `--entry-fb-after-mmu`。独立解包对比确认只修改第二阶段 Image 和对应校验和。文字渲染及跳板指令均对照 ARM64 交叉汇编，另核对分支和重放的 ADRP。
- v9 载体 SHA256 `6e924d51bff9f6d8e3ece92d479931c92cd9b89e44cd2046801e1bf949458626`，第二阶段 SHA256 `83b6bdb2bf018f4d915f459942014917796e571cd382acc26a1cb697756738e5`。真机已写入 A 槽 recovery，记录保存在本机 `artifacts/2026-11-27/v9/`。

从当前 Image 的内嵌配置确认，已有 VT console 和 framebuffer console，尚未启用 `CONFIG_FB_SIMPLE` 与 `CONFIG_PSTORE`。当前使用 52 位 VA 构建并启用 LPA2 回退逻辑，48 位配置对照已单独准备。固件 splash 文字可早于这些常规日志设施运行。

v9 操作者未看到任何色块或文字。R108 确认载荷装载和接受触发，后续原始串口仍多次出现 R108 报告，没有收到完整 6.18 报告。主机时间 +88.434 秒串口断开，+93.109 秒设备出现在 Fastboot。v9 无法判断是否执行了 MMU 开启指令。

v10 启用 `--trace-handoff`，在 R108 中记录调用 `kexec -e` 前的 uptime 与在线核，以及调用意外返回时的状态。独立解包确认与 v9 的差异仅在第一阶段的 `bin/load-check`。6.18 Image 和可读检查点保持逐字节相同。v10 载体 SHA256 `398f344642f43ff4bfec0ff7695363554387d6630940110cb831935e979e1c37`，已写入 `recovery_a` 并启动。

v10 真机确认青色色块和两处 `MMU ON`。左右各一次是文字渲染的预期结果。原 `__enable_mmu` 已返回到 identity map，且返回时 SCTLR.M 为 1。R108 的第四份报告到主机后停止输出，调用前新增的日志没有出现在下一份报告中，150 秒内也未收到 6.18 CDC。画面确认 6.18 已越过交接和开启 MMU 两道关口。

v11 保留上述文字，在原 `__pi_early_map_kernel` 返回后、跳转 `__primary_switched` 前，于下一行显示 `MAP OK`。核对了独立解包、第二阶段校验和、分支、像素范围和挪到同页跳板的 LDR 字面量目标。通过 `--entry-fb-after-early-map` 重建。v11 载体 SHA256 `34a91682b0f2a2c0612f6c0106a641f733945c06bd4627f5bd19bbe6d7236821`，第二阶段 SHA256 `f921a0a6cbedb0a799937dda57bede161adc347f40c9a741c284a9e24b305809`。已写入 `recovery_a`。

v11 真机确认出现 `MAP OK`。原 `__pi_early_map_kernel` 已返回，包含 FDT 映射、早期特性读取及内核虚拟地址映射和适用的重定位。当前位置在跳转 `__primary_switched` 之前。下一处应检查这一虚拟地址跳转、异常向量安装及 `start_kernel`，并记录 6.18 自己的日志。

v11 的 150 秒 USB 观察只收到 R108 第一阶段报告。主机时间 +75.174 秒 CDC 断开，+80.263 秒设备枚举为 Fastboot。A 槽 recovery 保留 v11。

v12 增加 `--entry-fb-virtual-entry`。保留 `__primary_switched` 的 BTI 入口，进入虚拟地址后以原 x0 中的镜像物理基址跳回 identity map，显示 `VA OK`。标记完成后恢复 SCTLR，在已验证地址重放被替换的启动指令，再回虚拟地址继续初始化。已独立解包对照 v11，核对 ARM64 指令及分支和写入范围。载体 SHA256 `e334dc2728306731c68870339cb10789dd43f1e5453e1ca4eba7581fa08b532a`，第二阶段 SHA256 `64f067df3a8ea6cdea9da6f6e1709519e7ef8f778d74cd52d23e0a352e52df76`，已写入 `recovery_a`。

v12 真机确认 `VA OK`，证明已通过虚拟地址跳转，进入 `__primary_switched`。150 秒内未取得 6.18 CDC；主机 +68.080 秒失去 R108 串口，+72.781 秒设备出现在 Fastboot。

v13 增加 `--entry-fb-c-entry`，在 `start_kernel` 执行初始 PACIASP 后，经 identity map 把第三行更新成 `C OK`，恢复原 SCTLR 与原 C 函数序言后再继续。运行时用 `kimage_voffset` 计算 identity 地址。已独立解包对照 v12，核对交叉汇编、VA/PA 换算及栈设置原指令。载体 SHA256 `0467e80e8128355187c9b85580861fd949d8b27786a65935110861adca648022`，第二阶段 SHA256 `08428566c1be23c106241e7f7e8235d87032ab82db777e73b51103c1c080e55c`，已写入 `recovery_a`。

v13 真机确认 `C OK`，证明已进入 `start_kernel`。150 秒内未取得 6.18 CDC；主机 +84.002 秒失去 R108 串口，+88.846 秒设备出现在 Fastboot。

v14 增加 `--splash-console`。[6.18 原生 efifb earlycon](https://raw.githubusercontent.com/gregkh/linux/v6.18.64/drivers/firmware/efi/earlycon.c) 通过 `screen_info` 映射 framebuffer。[ARM64 setup_arch](https://raw.githubusercontent.com/gregkh/linux/v6.18.64/arch/arm64/kernel/setup.c) 在 early fixmap 可用后解析 earlycon 参数，并在此后移除 identity map。将本机已验证的 2944 像素宽、11776 字节步幅及起始 672 行写入锁定 Image 的 `screen_info`，范围 7913472 字节，落在实测的前 8 MiB 内。通过 `earlycon=efifb keep_bootcon` 启用，保留原 EFI 运行时限制。解包确认 Image 仅改动该 64 字节结构，另更新了命令行与相应校验和。载体 SHA256 `9476fe982a6da9e450c240a63605d43c013350efce75d8e37e86e18935a83e1e`，第二阶段 SHA256 `24289b982b7bea826df2dd567e6b3bd11291eb052780a55985bb93b8db5d397c`，已写入 `recovery_a`。

v14 真机确认屏幕出现多行 Linux 启动日志，固件帧缓冲上的 efifb earlycon 可用。具体尾部文本待现场采集。

v14 的照片确认已执行至驱动 initcall。约 2.59 秒，`cam_cc_sm8250_probe → clk_trion_pll_configure → regmap_read → regmap_mmio_read32le` 期间报告异步 SError，约 2.71 秒结束 panic。该栈是故障发生时的执行路径，异步异常的确切总线原因仍未确定。原始照片保存在本机 `artifacts/2026-11-27/v14/panic-screen.jpg`。150 秒内未取得 Linux 6.18 CDC。

v15 的对照只将第二阶段 DTB 的 `/soc/clock-controller@ad00000`（`qcom,sm8250-camcc`）设为 `status = "disabled"`，避免相机时钟驱动 probe。该变更仅用于验证能否绕过本次 panic，禁用期间相机时钟不可用。

v15 载体 SHA256 `9d094fff05f662e28b09b92c86165cd59a655b3fdeeb9c2672c07a8f01782d2d`。已独立解包核对；删除新增属性后，DTB 逐字节等于 v14，6.18 Image 保持相同。已写入 `recovery_a`。

[同型号 6.12 R192–R197 相机调查](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/docs/CAMERA_INVESTIGATION.md) 同样记录 CAM_CC 首次寄存器读取挂起，在原厂 4.19 recovery 也观察到读访问异常。其相同交接路径还观察到 VIDEO_CC 不可读。该历史证据与当前相机栈吻合，电源域、互联或固件权限的具体根因仍需实测。

v15 现场报告启动日志继续滚动，随后全屏变灰。150 秒内未取得 6.18 CDC，也没有采集到最后几行，无法从灰屏判断当时的内核状态。主机 +104.599 秒失去第一阶段 CDC，+109.171 秒看到 Fastboot。

v16 增加 `--splash-console-only`，仅给第二阶段加 `video=efifb:off`，用于避免 [后期 efifb 驱动 probe](https://raw.githubusercontent.com/gregkh/linux/v6.18.64/drivers/video/fbdev/efifb.c) 接管或清屏，保留 `earlycon=efifb keep_bootcon`。已独立解包验证 Image 与 DTB 逐字节等同于 v15，文件差异仅命令行及校验和。载体 SHA256 `5999b318614f60d23e205bc71586bd164ab4fef7e9a16279dcda025049cb96d7`，已写入 `recovery_a`。

v16 现场仅见 Lenovo，无色块与 Linux 屏幕日志。主机 +42.052 秒收到 R108 的调用前标记（内核 uptime 24.54 秒，在线 CPU 0–7），此后仍每约五秒收到 R108 报告。最后一份 R108 报告在 +87.290 秒，CDC 在 +91.723 秒断开，+96.422 秒重新看到 Fastboot。150 秒内未见调用返回记录或 6.18 CDC。结论仅限这次未观察到交接，`video=efifb:off` 对灰屏的影响待另行验证。

按用户要求结束本轮真机测试。仅将修复触控的 TWRP 刷回 `recovery_a`。设备启动到 TWRP 3.7.1_12-0，自 A 槽按镜像长度读回，SHA256 与已验证镜像一致（`80dfaf0bb12b2e03243f526cd37e99972cc7bcef4af82c489a34a228abbff6d8`）。随后正常启动 C15，ADB 确认 `sys.boot_completed=1`、槽位 `_a`、版本 `OPD2413_15.0.1.801(CN01)`、内核 `4.19.325-perf++`。原始记录保存在本机 `artifacts/2026-11-27/c15-return/`。

## VIDEO_CC 对照与重启诊断

继续沿用本日分支与 Issue 核对。协作分支 `af173bd`，上游 `exp/native-display-6.18@9ae8564`。同机型 6.12 R195–R197 记录了 VIDEO_CC 读访问挂起，本地参考快照提交为 `d157b92721fbeeab823f56a677b3593babf3afe6`。从 v15 的第二阶段 Image 提取内嵌配置确认 `CONFIG_SM_VIDEOCC_8250=y`，其 DTB 的 `/soc/clock-controller@abf0000` 默认启用，使用它的 Venus 节点已禁用。

v17 从 v15 增加 VIDEO_CC 的 `status = "disabled"`。用 v15 DTB 执行 `fdtput -t s` 添加此属性，更新内存审计中的 DTB 哈希，再沿用 v15 的重打包参数。独立解包核对 boot v2 镜像 ID、第二阶段载荷校验和与 DTB 差异。删除该属性后，DTB 逐字节等于 v15。v17 载体 SHA256 `3c2c57164899507410f7aad274d4c5b560658c0a2c5cca7d4b8d5847a69aed16`。

真机在确认 `spinel`、同一测试序列号和 A 槽后成功写入 `recovery_a`。R108 装载成功并收到唯一触发。首轮 R108 最后一份报告在主机 +36.978 秒，+61.690 秒串口断开。+79.371 秒再次打开 R108 串口，内核的首次 CDC 绑定时间从首轮的 1.685338 秒变为 1.582406 秒，确认进入第二次 R108 启动。150 秒内未收到 6.18 CDC。操作者报告屏幕停留在 Lenovo 标志，随后手动进入 Fastboot。VIDEO_CC 禁用后能否到达第二阶段以及复位来源仍待定位。测试结束时 v17 留在 `recovery_a`，设备在第二轮 R108 等待触发超时并卸载第二阶段载荷。

v18 在 v17 的重打包命令上加 `--trace-handoff-state`。第一阶段 CDC 报告加入 Linux boot ID 和 PMIC 启动、复位原因。调用 `kexec -e` 后若进程仍在运行，六秒时采样一次其等待点和内核栈。此选项将执行调用改为启动一个可采样的子进程并等待其退出。独立解包确认仅 `bin/load-check`、`bin/usb-init` 两个脚本发生变化，并通过 `sh -n`。PMIC 过滤对历史真机日志能匹配上电和掉电原因。v18 载体 SHA256 `8ff9a83d2279f4b20b2b1f6afa7dadb5583ac4eefab9a98398b733b86a4a5d6e`。构建、校验和串口记录保存在本机 `artifacts/2026-11-27/v17/` 与 `v18/`。

v18 在同一设备 A 槽写入成功。主机 +27.044 秒发送唯一触发，+37.237 秒收到首轮最后一份 R108 报告，+62.189 秒串口断开，+79.894 秒再次打开 R108 串口。两次 Linux boot ID 从 `1cea1a0c-9ca2-4bb2-9aa0-493549be655e` 变为 `ec15119d-6523-4319-b3b8-be65c4673bbf`。两轮 PMIC 原因文本一致，SID0 都记录 Hard Reset、冷启动和 PS_HOLD。150 秒内未采到 6.18 CDC、kexec 返回或六秒时的等待栈。结果确认发生了新一轮 R108 启动，复位发生前的执行位置仍待定位。

v19 从 v18 加 `--stage1-single-cpu`，将 `maxcpus=1` 追加到 R108 的 boot v2 命令行，用于排查与第一阶段多核关闭有关的交接问题。离线比较确认只有头部命令行字段变化，主机观察脚本检查 R108 只报告 CPU0 在线后才触发交接。v19 载体 SHA256 `b9f0fe37bff81698066df3731bd5006eb30ff470914096968189885c9e098429`。镜像与比较记录保存在本机 `artifacts/2026-11-27/v19/`。

v19 真机确认 R108 只有 CPU0 在线。触发后六秒采得 `kernel_kexec → kernel_restart_prepare → __usermodehelper_disable+0x38`。对实际 R108 Image 做符号恢复和 ARM64 反汇编，确认 +0x38 是调用 `down_write(&umhelper_sem)` 后的返回地址；映射到 `schedule_timeout` 的调用在 +0x88。R108 中对这把锁的读锁函数的直接调用来自 `firmware_fallback_sysfs`，固件回退是当前优先验证的竞争来源。+99.066 秒仍收到首轮 R108 报告，+124.499 秒断开，+142.726 秒重开 R108 CDC。boot ID 变化确认再次重启。150 秒内没有取得 6.18 CDC。

v20 在调用前尝试通过 proc sysctl 禁用固件回退，并准备终止待处理请求。真机写入成功，但在检查 sysctl 时失败，随后确认 `kexec_loaded=0`，原 R108 继续输出至观察结束。原始脚本、镜像和日志保存在本机 `artifacts/2026-11-27/v20/`。v20 载体 SHA256 `c9649d2e014d29049ef5b0ed087ced60d835ee78709b43eb40d7c4ffd396bc68`。

v21 的 `--stage1-no-firmware-fallback` 根据实际 R108 Image 的 `firmware_config_table` 重定位，将 `fw_fallback_config + 4` 的 `ignore_sysfs_fallback` 初始值改为 1。独立比较确认相对 v19 只有 R108 Image 文件偏移 `0x2e687ec` 的一字节变化，以及 boot v2 镜像 ID 的更新。载体 SHA256 `b2e26bfa958e1fd6f33d8c8a5158d7a19332f5d50d6fe6fa3dc86c3f34dc6c05`，镜像与比较记录保存在本机 `artifacts/2026-11-27/v21/`。

v21 在同一设备 A 槽写入成功。首轮 R108 仅 CPU0 在线，主机 +27.902 秒发送唯一触发，+38.135 秒收到首轮最后一份报告，+63.068 秒串口断开，+81.432 秒重新打开 R108 CDC。boot ID 从 `94ca3021-7080-4345-b7d6-bd2e6a505a77` 变为 `473606fa-56a8-436c-a3f4-cd80934d93fe`。相对于 v19，触发后的首轮 R108 报告更早停止，本轮没有采到等待栈。150 秒内没有 6.18 CDC 或画面记录，交接和复位前的执行位置仍待定位。

v22 从 v21 加 `--splash-console-only --splash-initcall-debug`。第二阶段加 `video=efifb:off initcall_debug`，用于保留 efifb earlycon 输出，并记录每个 initcall 的开始与返回。独立解包核对只改了第二阶段命令行与相应校验和。载体 SHA256 `e0a08de8326c30c86525eb26c47948e33d2b041ce51567535180a643eef523fb`，镜像与比较记录保存在本机 `artifacts/2026-11-27/v22/`。

v22 真机在同一设备 A 槽写入成功。现场录像 2.200 秒的帧同时显示 `MMU ON`、`MAP OK`、`C OK`，随后滚动 Linux 6.18 启动日志。9.233 秒仍见启动输出，尾部能辨认出 IPMI System Interface 初始化信息，画面模糊，具体 initcall 待确认。9.267 秒开始转灰，9.300 秒全灰，16.400 秒仍灰，16.600 秒已黑屏。录像和主机记录缺少可精确对齐的共同时间点。原始 MP4 SHA256 为 `8f76ee54da930b4eae8918a450ce9121e56ba86d0c3f575566dcd563be77315c`，抽帧保存在 `artifacts/2026-11-27/v22/video-upright/` 和 `video-detail/`。

v22 主机 +27.878 秒发出唯一触发，+38.025 秒收到首轮最后一份 R108 报告，+63.241 秒串口断开，+81.596 秒重开 R108 CDC。boot ID 从 `5b4c707f-e0e8-4af7-8b3f-5b29f754e360` 变为 `7f58ade8-29f2-497b-acdd-4274a23e5754`。录像证实该轮已接管到第二阶段，150 秒的 USB 观察中未收到第二阶段 CDC，灰屏及后续复位原因仍待定位。

v23 对照 v22，仅给第二阶段追加 `clk_ignore_unused`（`--splash-keep-unused-clocks`），检验开机时未使用的时钟被自动关闭是否影响固件画面或后续启动。v22 使用 USB 诊断内核，第二阶段 DTB 的 `/soc/display-subsystem@ae00000` 已禁用，实际 Image 内嵌配置中无 `CONFIG_DRM_MSM`。两版 boot v2 ID 和第二阶段载荷校验和已核验，解包后只有第二阶段命令行及其校验和不同。载体 SHA256 `1cb5e2206e1c6141035815aef5fc383fe7337d4b52f15b322e061601cde8ce08`。

v23 真机写入 `recovery_a`。主机 +27.859 秒发出唯一触发，+38.075 秒收到首轮最后一份报告，+63.139 秒 CDC 断开，+81.631 秒重新打开 R108 CDC。boot ID 从 `ee823e73-df84-49f3-ae6e-4dffd75fa534` 变为 `6ded51f6-4abd-4251-949c-67ffc92acf8e`。150 秒内仍无 6.18 CDC。此轮没有采集屏幕，参数对灰屏的影响待画面核对。原始记录保存在 `artifacts/2026-11-27/v23/`。

v24 以 v22 为对照，加 `--splash-show-debug` 将第二阶段 `loglevel=7` 改为 `loglevel=8`，让 `initcall_debug` 的调试级消息也有机会出现在 efifb earlycon。核对 boot v2 ID、第二阶段所有载荷校验和，解包后只有控制台级别和对应校验和发生变化。载体 SHA256 `1e8601acba075cec63873c9bb78c02a385550e048f2785f3a5b69abda3e441cc`。

v24 首次真机写入 `recovery_a` 成功。主机 +27.824 秒触发，首轮最后一份 R108 报告在 +38.075 秒，+75.643 秒 CDC 断开，+94.062 秒再次打开 R108 CDC。boot ID 从 `b79c3998-8114-49a7-abc9-b3e9d310e853` 变为 `39516ac4-6d38-4d32-9445-445c4b20bd11`。150 秒内无 6.18 CDC，现场没有拍到可读帧。

为录像重刷同一 v24。主机 +27.955 秒发出唯一触发，+76.005 秒 CDC 断开，+94.389 秒重新打开 R108 CDC。boot ID 从 `457a4d96-8fad-4239-96f3-381c45df916a` 变为 `e6cce187-fa3e-4cab-96ce-27473c3757c0`。150 秒内无 6.18 CDC。录像 `IMG_0167.MOV` SHA256 `0ff61906c083272388b0ef8f3a0051a0e84b2fed830c1821cb1da09335b36460`，关键帧和 USB 原始记录保存在 `artifacts/2026-11-27/v24/recording-retry/`。

录像 13.560 秒帧末行显示 `cam_cc_sm8650_driver_init+0x0/0x28 returned 0 after 45 usecs`，内核时间约 8.75 秒。13.595 秒画面开始变灰且仍有残影，13.628 秒已灰。对实际 6.18 Image 恢复符号，并从 initcall 表按 ARM64 相对偏移解码，紧接着是 `disp_cc_sm6115_driver_init` 和 `disp_cc_sm8250_driver_init`。最后一条清晰日志证明 SM8650 的注册调用返回，近邻顺序将本机 DISP_CC 列为优先对照。帧间日志和复位发起方仍待确认。同机型 R194 曾在互联驱动未启用时实测 DISP_CC 寄存器读访问异常，启用互联后可读。

v25 在 v24 的第二阶段 DTB 中仅将 `/soc/clock-controller@af00000`（`qcom,sm8250-dispcc`）标为 `disabled`。删除新增属性后恢复为 v24 的逐字节相同 DTB。已复核 boot v2 ID、解包内容及载荷校验和。载体 SHA256 `d50881f90bd640a2d418b2734816e6d8cc76cba88967faccbf01ad1d9aa30686`。

## DISP_CC 对照与 PMIC 父中断

v25 在同一设备 A 槽写入成功。两段录像属于同一次启动。第一段 `IMG_0168.MOV` 越过 v24 的灰屏位置，录到 `deferred_probe_initcall` 期间的 `[16.182629] probe of 6002000.stm returned 0`。录制暂停后，第二段 `IMG_0169.MOV` 接到内核时间 20.59 秒附近的 Linux IRQ 127 重复打印，最后可读时间为 21.045 秒。之后黑屏，出现 bootloader 解锁提示和 Lenovo 标志。两段之间的日志缺失。原始视频 SHA256 分别为 `db90023343d078e292cd6c1029ce16e6b223bf720cac276a48df8651156f9d5a` 和 `87bdc723c6d1dfc5b7ccaf62bc847d983bf654ebe1c6ad9fb02a94c5c5caa1f2`。相邻证据保存在本机 `artifacts/2026-11-27/v25/video-168-detail/frame-023.377.jpg` 和 `artifacts/2026-11-27/v25/video-169-detail/frame-000.000.jpg`。

IRQ 127 的描述符显示 `pmic_arb_chained_irq` 和 `qcom_pdc_gic_chip`。`bad_chained_irq` 出现在描述符的 action handler 字段。实际 6.18.64 Image 的反汇编确认 `pmic_arb_chained_irq` 调用 `handle_bad_irq`，对应源码在未分派任何子 IRQ 时进入该路径。v25 DTB 和同机运行时 FDT 的 `periph_irq` 均指向 PDC 输入 1，触发方式为电平高。具体 PMIC 子中断和复位发起方仍未知。

v25 主机 +27.849 秒触发交接，+75.670 秒 CDC 断开，+93.948 秒重新打开 R108 CDC。R108 boot ID 从 `7785836a-609c-4210-a25e-55d938bce88d` 变为 `c1a29d07-5fcd-4852-8fc3-653b96d0060c`。150 秒内无完整 6.18 CDC 报告。

v26 在 v25 参数上加 `--splash-skip-bad-irq-dump`，将第二阶段 Image 文件偏移 `0x17750c` 的 `CBNZ` 改为 NOP，跳过 `handle_bad_irq` 的描述符打印，保留限流调用、中断计数及链式处理。独立解包核对 boot v2 ID、所有第二阶段载荷校验和、指令及 DTB 和命令行。载体 SHA256 `fe92802588d1df1288ae15c23480f09b7b10a768477b1db02b4082a06fa61df5`，第二阶段 Image SHA256 `dd3bbbdd5d71d99a2532a17de197af20ce2bf11cf29b056160cf96e260db6b72`。复核产品 `spinel`、序列号 `HA1YBASN`、A 槽、bootloader Fastboot 和分区大小后，成功写入 `recovery_a`。

v26 录像 `IMG_0170.MOV` 拍到 `deferred_probe_initcall`，内核 15.008462 秒时 `6002000.stm` 的 probe 返回 0，最后一条可读日志为 `[15.228841] print_irq_desc: 1352408 callbacks suppressed`。限流器仍运行，完整描述符已不再刷屏。录像 24.658 秒仍显示此行，25.113 秒已黑屏，之后再次显示 bootloader 解锁提示。录像 SHA256 为 `78e206bf4c1275ed51a1c5646f0d967632dd186222d1a90b09b04c7acb593b5b`，抽帧在本机 `artifacts/2026-11-27/v26/video-170-detail/`。

v26 主机 +27.844 秒触发交接，+74.408 秒 CDC 断开，+92.908 秒重开 R108 CDC，+120.998 秒枚举为 Fastboot。R108 boot ID 从 `b802c753-c384-4a19-b94d-29f513460409` 变为 `3c4b5844-ff99-457c-aeef-1da2837a9d34`，150 秒内无完整 6.18 CDC 报告。两次 R108 的 PMIC 原因文本一致。压掉完整描述符后设备仍复位，且录像捕捉到大量进入限流路径的调用。复位发起方和 PMIC 子中断仍待定位。

v27 在 v26 的第二阶段 DTB 中，只将 `/soc/spmi@c440000` 的 `periph_irq` 从 PDC 输入 1 的电平高改为上升沿。同一套 6.18.64 的 PDC 驱动对这两种触发类型配置 PDC 和父 GIC。上升沿仅供验证持续中断是否影响启动。独立解包核验 boot v2 ID 及所有第二阶段载荷校验和，确认 DTB 只有触发类型所在的一字节变化。载体 SHA256 为 `9f5340c0368a0626b8b162e970f352e88a2ee9e950f716f9ee3e4c3425331888`，已核对同一测试设备和 A 槽，并成功写入 `recovery_a`。镜像、DTB、对照及采集记录保存在本机 `artifacts/2026-11-27/v27/`。

v27 录像 `IMG_0171.MOV` 的最后一条可读日志为 `[15.064991] probe of 6002000.stm returned 0 after 2335 usecs`，仍处于 `deferred_probe_initcall`。录像 21.993 秒仍显示该行，24.997 秒已黑屏，之后再次出现 bootloader 解锁提示。已检查的尾部画面未见 v26 的 `callbacks suppressed`。该差异只反映画面中的输出，实际 IRQ 计数未知。录像 SHA256 为 `da9a47c9decadf39e9e89135bd6458a66e3dd06dda6d74bd73d2fcbbd2ddfaaa`，正向关键帧在本机 `artifacts/2026-11-27/v27/v27-last-log-upright.jpg`。

v27 主机 +28.044 秒触发交接，+74.821 秒 CDC 断开，+93.138 秒重开 R108 CDC，+118.809 秒枚举为 Fastboot。R108 boot ID 从 `574303ab-929d-4c52-bad9-302bd4fdab36` 变为 `cc5579cb-64ac-440e-8a1c-ca0a6caff850`。150 秒内无完整 6.18 CDC 报告。将父中断改为上升沿后仍发生复位，画面显示 STM probe 已经成功返回。

v28 在 v27 参数上加 `--splash-trace-deferred-probe`。对锁定 Image 中 `really_probe_debug` 的原 `BL really_probe` 加调用跳板，在 `driver_deferred_probe_enable` 置位后先输出 `probe start` 和设备名，再恢复原参数并进入 `really_probe`。原有的返回日志保留。已核对 ARM64 交叉汇编、分支与全局变量地址、boot v2 ID 和载荷校验和。独立解包确认只有第二阶段 Image 的调用指令、文本对齐区内的跳板及对应校验和变化。载体 SHA256 为 `1ec15ede2edb241f4a8f09e209a0a8ad0b8d95e934cd9fcac43f0a041ab443f7`，第二阶段 Image SHA256 为 `bd5f07093a1f0374ff07e7273d6c265d7f626ec07ba46e3a99d918b4e7992cc8`，已在复核测试机身份与槽位后写入 `recovery_a`。

## v28 真机结果与交接

`IMG_0172.MOV` 拍到 v28 的 probe 入口标记生效。内核时间 `15.027514` 秒进入 `deferred_probe_initcall`，随后 SMEM、SoC 信息和 CPU0–7 电源域的探测均返回 0。尾部可读日志如下。

```text
[15.065524] probe start: 6002000.stm
[15.067909] coresight stm0: STM32 initialized
[15.069711] probe of 6002000.stm returned 0 after 4187 usecs
[15.071727] probe start: f100000.pinctrl
```

录像时间 24.692 秒仍显示上述最后一行，24.793 秒已黑屏，随后出现 bootloader 解锁提示。画面未出现 `f100000.pinctrl` 的返回行。原始录像留在 QQ 下载目录，SHA256 为 `809746c16f1cfcfa92ab16272f2fb32806c7997e5fff102e87c1976ddee2b70e`。工作区的相邻帧位于 [24.692 秒](../../artifacts/2026-11-27/v28/video-172-detail/frame-024.692.jpg) 和 [24.793 秒](../../artifacts/2026-11-27/v28/video-172-detail/frame-024.793.jpg)。

v28 在主机 +27.849 秒触发交接，+74.470 秒 CDC 断开，+92.938 秒重开 R108 CDC。R108 boot ID 从 `e2ade3fc-5857-4f60-b236-7259c26ebb8e` 变为 `39c7931f-0acc-45a4-bd85-915d21895534`，确认复位后重新启动 R108。150 秒内未收到完整的 6.18 CDC 报告，仍无法确认到达 `/init`。录像、内核和主机时间分别记录，缺少共同的精确同步点。[USB 时间线](../../artifacts/2026-11-27/v28/v28-timeline.txt)

`f100000.pinctrl` 对应第二阶段 DTB 的 `/soc/pinctrl@f100000`，compatible 为 `qcom,sm8250-pinctrl`，三个寄存器区为 west、south、north。v28 的入口标记位于 `really_probe()` 调用前，当前证据将最后可见执行位置缩小到 TLMM 设备的探测入口。驱动框架仍会先处理 supplier、默认 pinctrl 和 DMA 配置，随后才调用驱动回调。下轮优先在 `really_probe` 调用驱动回调前和 `sm8250_pinctrl_probe` 入口各增加检查点。若已进入回调，再沿 `msm_pinctrl_probe` 的寄存器映射、父 IRQ 获取、pinctrl 注册和 `msm_gpio_init` 分段检查。复位发起方和 v25–v26 的 PMIC 子中断仍未知。

**交接状态。** 2026-11-27 19:46 北京时间复核 `spinel`、序列号 `HA1YBASN`、A 槽，设备处于 bootloader Fastboot，`recovery_a` 保留 v28。工作区在 `collab/twrp-pstore-readback@af173bd`，当日已核对 `origin/exp/native-display-6.18@9ae8564` 和第一阶段 Issue。重打包脚本与交接文档的改动保留在工作树。镜像、日志、抽帧和核验文件是本机 Git 忽略产物。[镜像哈希与文件名](../../artifacts/2026-11-27/v28/candidate.json) · [设备状态](../../artifacts/2026-11-27/v28/handoff-device.txt)

重建 v28 时，将已验证的 v27 `board-spmi-parent-rising.dtb` 和 `audit.json` 传给重打包脚本，打开 `--splash-trace-deferred-probe`。完整的构建参数保存在 [v28 构建命令](../../artifacts/2026-11-27/v28/build-command.txt)。接续真机验证继续按本项目的 Fastboot 约束执行。
