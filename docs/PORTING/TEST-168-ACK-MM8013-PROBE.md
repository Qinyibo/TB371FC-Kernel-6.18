# 168 · ACK MM8013 电量计

164 R2 的 `/sys/class/power_supply` 为空。该环境的 Android 电量和充电状态无有效读数。原厂 DTBO 第 2 和第 7 项均把 `mitsumi,mm8013c06` 的 `0x55` 子节点接到 `qupv3_se3_i2c`。ACK 的对应控制器是 `/soc@0/geniqup@9c0000/i2c@98c000`。当前板级 DTB 启用了父控制器和 DMA，I²C3 为禁用，缺少电量计子节点。[原厂第 2 项](../../host-work/board-reference/dtbo-dts/port-dtbo.2.dts) · [原厂第 7 项](../../host-work/board-reference/dtbo-dts/port-dtbo.7.dts) · [此前 Linux 探测树](../../patches/peripherals/0004-arm64-dts-qcom-add-tb371fc-mm8013-probe.patch)

168 复用 164 的内核、命令行和只读 TF 载荷。DTB 打开 I²C3，给上游 `mm8013` 驱动添加 `mitsumi,mm8013`、地址 `0x55` 的节点。反向移除节点并还原总线状态后，规范化 DTB 与 164 完全一致。沿用既有补丁，在板级 `lenovo,tb371fc` 条件下接受原厂 `0x0103` 电池标识。驱动 probe 发送一次 `0x0008` 标识查询命令，其他属性从寄存器读取，驱动没有充电设置和校准入口。该候选只验电量计，充电状态、USB-PD 和温控分开验收。[原厂标识兼容补丁](../../patches/peripherals/0003-power-supply-mm8013-recognize-tb371fc-pack-id.patch)

用 Android Clang r596125 和装机 Image 对应的构建头及 `Module.symvers` 编译。模块 vermagic 与当前 ACK 相同，13 项 CRC 全部一致，无额外模块依赖。先于 Android 交接加载，失败时留 `insmod` 日志继续启动。模块 SHA-256 `32e003d36cf1bdd6276590393e1152b5fd902ed119f66394d678389363ffe417`。载荷工具 `tools/ack-workflow/add-mm8013-to-payload.sh` 已在第二个 ext4 目录实际运行。DTB 和启动脚本可复现，模块仅 20 字节的 GNU build ID 随目录变化，因而复编的 initramfs 全包哈希也不同。

Recovery 83,939,328 字节，`D:/capture/test-168-ack-battery-gauge/tb371fc-android16-firststage.img`，SHA-256 `0a0cd892224b246ae084b857a71f1d4893f8112d0a3f58c82f8ccd5b35847572`。boot v2 封装、两阶段回读、首阶段内核/DTB/DTBO 对照，以及二阶段模块回读已通过。

## 真机读数

06:52 由 167b 经认证 ADB 回同机 bootloader Fastboot。复核 `<DEVICE-SERIAL> / spinel / a`、已解锁、非 userspace Fastboot、100 MiB `recovery_a` 与同机原备份，Fastboot 读到 3672 mV，`battery-soc-ok=yes`。仅刷 `recovery_a`，无需拔卡或按键。该轮 R108 同机日志读出 MM8013 标识 `0x0101` 并 probe 成功。本机实测覆盖该标识，原厂记录的 `0x0103` 兼容分支仍待对应电池实测。

ACK 的 I²C3 以默认 100 kHz 启动。89.213 秒加载模块，认证 ADB 在同一新启动 ID 上确认 `i2c-3/3-0055` 已绑定 `/sys/bus/i2c/drivers/mm8013`，`/sys/class/power_supply/mm8013` 已注册。110.86 秒读到 `present=1`、`capacity=5`、`voltage_now=3680000`、`temp=234`，即 5%、3.680 V、23.4°C。同次首读电压与刷前读值相差 8 mV。最初一笔电流为 `0`，当时电量计标记 `Charging`。这两项只能记录当时的传感器结果，实际 USB 充电能力仍需独立验证。

236.43 秒 Android `sys.boot_completed=1`，`health-hal-2-1=running`。`dumpsys battery` 返回 `present=true`、5%、3.636 V、23.3°C、`status=3`。同次内核先后读到 4%、3.621–3.636 V、23.3–23.4°C，状态为 `Discharging`，电流读数约 0.77–0.98 A。Android `USB powered` 和 `AC powered` 都为 false，`Charge counter` 为 0。电池识别、电量、电压和温度已通过真机；同一插线状态下，ACK 充电路径未通过。Android 和内核的电量刷新时序尚未量化。

源码和设备树复核确认当前二阶段只有 `/soc@0/spmi@c440000/pmic@0`，没有原厂 PM8150B `/pmic@2` 对应的 SMB5 充电器。当前 `CONFIG_CHARGER_QCOM_SMB2` 关闭，且锁定树的 `qcom_smbx.c` 的 OF 匹配只覆盖 PMI8998、PM660。首阶段 R108 能识别 USB sink 并请求 500 mA 的输入电流限制，这条日志本身不能测出电池实际充电电流。后续需用电源入口、充电限流、温控保护与电池净电流一起验证 PM8150B 充电链路，避免把 MM8013 电量计打通当成充电打通。

254.09 秒在 4% 放电状态，经认证 ADB 请求普通重启。06:58:15 实际枚举到 R108 recovery，原厂 Android 未确认；R108 约 78 秒报告未收到交接命令。168 首阶段原打包件未包含 `tb371fc-reboot`，没有实测有效的首阶段超时回 Fastboot 路径。主机已停止首次采集。原始总线样本在 `D:/capture/test-168-ack-battery-gauge-live` 与同名 `-aux`。[脱敏实机记录](../../evidence/los23/local-test-168-ack-battery-gauge-live/battery-readback.txt)

为退出 R108 等待，主机在下一次串口重枚举后完成一次握手。新 ACK 启动 `e50fecc7-a6ae-4393-ab52-5fa495996a7a` 在 111.84 秒通过认证 ADB，仍读到 4%，随后用 `adb reboot bootloader` 成功回到同机 Fastboot，未新增刷写。07:06:22 复查 3667 mV 和 `battery-soc-ok=yes` 后请求 `fastboot reboot`，07:06:41 仍枚举 R108，07:07:01 再确认。保留此现场并停止继续启动 ACK；原厂 Android 和实际充电未能远程确认。新采集目录 `D:/capture/test-168-restore-stock-fresh-r108` 与同名 `-aux`。

## 恢复原厂系统

同机早期实测证实 `fastboot reboot recovery` 留下的 `boot-recovery` 标记会让普通重启继续进入诊断 recovery。此前恢复原 TWRP 并启动一次后，标记清除，随后成功启动 ColorOS 16。168 的现场与历史故障一致，本轮未新读到真实 `misc` 内容。[历史实机恢复步骤](24-2026-11-28-OVERNIGHT-SUMMARY.md#b2-测试后的历史状态与恢复记录)

`scripts/run-tb371fc-unattended.py --restore-original` 复用原队列的设备核对和写入入口。默认仅核验同机备份。充电后进入 bootloader Fastboot，再带 `--execute` 执行。流程只写原 TWRP 到 `recovery_a`，从恢复系统或原厂 Android 读回完整 100 MiB 并核对备份哈希，若先启动 TWRP，再用同机 ADB 重启，最后核对 ColorOS 构建、A 槽和 `sys.boot_completed=1`。脚本没有直接写 `misc`。本机用真实备份通过离线校验，设备绑定错误时拒绝。电量拒绝、TWRP 恢复顺序和哈希不符停止已做主机测试，本轮未执行刷写。

```powershell
$backup = '<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001'
python -B scripts/run-tb371fc-unattended.py --restore-original `
  --adb 'E:/android-sdk/platform-tools/adb.exe' --fastboot 'E:/android-sdk/platform-tools/fastboot.exe' `
  --serial <DEVICE-SERIAL> --android-build 'OPD2413_16.0.0.210(CN01)' `
  --backup "$backup/recovery-original.img" --backup-evidence "$backup/recovery-original.json" `
  --out 'D:/capture/test-168-stock-recovery-verified'
```

## PM8150B 充电驱动离线核对

固定 ACK 提交 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`。在独立目录核对上游 SMB5 v4 及其五个前置补丁，前置 1、2、4、5 均可反向匹配。前置 3 不能机械匹配，当前源码已经用最小值与步进计算选择码、去掉旧的 `+1`，并保留最大值检查。v4 绑定补丁可直接应用，驱动补丁有两处失败，分别是 Kconfig 文案和电源注册描述符、SMB2/SMB5 初始化序列所在区间。脱机差异保存在 `D:/capture/tb371fc-smb5-v4-audit/ordered-fit.log` 和 `v4-2-rejects.txt`。[SMB5 v4 原始补丁](https://lore-kernel.gnuweeb.org/linux-pm/20260820-submit-qcom-smbx-send-v1-v4-0-818dabb2771e%40snyders.xyz/) · [前置补丁](https://lore-kernel.gnuweeb.org/linux-pm/20260812-qcom-smbx-fixes-v1-1-eb48246be599%40snyders.xyz/)

固定 ACK 的 `power_supply_desc` 没有 v4 使用的 `init` 回调。回移还需核对电源注册前的充电限值、启用和错误恢复顺序，避免把现有 SMB2 的 `CHGR_CFG2` 序列移到 SMB5。板级验证还缺同机制约的浮充电压、充电电流、JEITA 温区及 USB-PD 和 SMB1390 并联路径的职责分配。该轮仅作源码核对，170 上机仍使用 MM8013 电量读数和原来的供电配置。

## 同机原 TWRP 供电对照

2026-12-04，229 回退后的原 TWRP 运行 4.19.157-perf+。同一条主机 USB 线下，`battery`、`usb` 和 `pc_port` 均绑定原厂 `qcom,qpnp-smb5`，`bms` 单独绑定 MM8013。电池为 65%、4.055 V、22.4°C，状态 Charging。主机口 `pc_port/online=1`，`usb/real_type=USB`，输入电流约 478 mA。该次 `usb/online=0` 与主机口的在线读数并存，判断电脑 USB 供电时需同时查看两处。电池 `current_now=0`，这次取样没有量出电池净充电电流，229 当时为何失联也仍未知。原始只读输出为 `D:/capture/test-229-scratch-pdb-traverse-r2/stock-twrp-power-reference.txt`。

运行中的原厂设备树把 SMB5 放在 `/soc/qcom,spmi@c440000/qcom,pm8150b@2/qcom,qpnp-smb5`，同时提供电池数据、并充配置、JEITA 区间、普通与 PD 两组热限流表。保留的原始字节位于同一目录下的 `stock-power-live-dt.txt` 和 `stock-power-policy-raw.txt`。原厂 DTS 属性上限包括 6 A 和 4.490 V，但实际允许电流还由充电模式、温度及其他投票共同决定。

在固定 ACK 源码上下载并读取上游电源框架注册回调补丁，用 `git apply --check --verbose` 核对两个 hunk。两处均通过，分别应用在 `power_supply_core.c:1855` 和 `power_supply.h:290`。这给 SMB5 v4 提供了发布 sysfs 之前同步初始化的回移入口。SMB5 驱动自身的冲突、板级接线及充电保护仍待编译与实机验证。[电源框架回调补丁](https://lists.openwall.net/linux-kernel/2026/07/27/43)

## 230 · 恢复机内 UFS 候选的电量计加载

对 229 实际 boot ramdisk 的回读确认，I²C3 已启用，`fuel-gauge@55` 的 compatible 和地址都正确，且 `bin/mm8013.ko` 已随 222 的同次构建打包。原生 UFS 首阶段脚本加载了显示模块，漏掉了 MM8013。本轮复用原有模块，匹配 vermagic 和 12 项导入 CRC。只在现有 Android 交接点前增加有超时和返回值记录的模块加载。原内核、DTB、命令行、其余 ramdisk 文件、权限和设备节点回读一致。[230 打包脚本](../../tools/ack-workflow/pack-ufs-gauge-diagnostic.sh)

`D:/capture/test-230-ack-load-gauge/test-230.img`，56,909,824 字节，SHA-256 `e4474df899bb22bc531264c916fdeb0f5c5e9c493e386f1f84df83a6fc9e4dec`。230 已出镜像，待真机确认 MM8013 驱动绑定及电量、电压、温度。SMB5 充电控制不在此镜像的改动中。设备仍在原 TWRP。

## 231 · ACK 电量计实机验收

原 TWRP 4.19.157-perf+ 的 `CONFIG_KEXEC` 关闭。231 复用 230 的同次内核、DTB 和 MM8013 模块，首阶段在锁定实体 UFS 后采样电量计，随后使用已验证的 PON 返回路径。测试在进入 Android 和加载面板之前结束。只写 `recovery_a`，无需 TF 卡。

`D:/capture/test-231-ack-gauge-probe/test-231.img`，SHA-256 `840c33475759e31c2eb0f6242e7e0fb5df69aa11900c932e3f6b2cb00d8b6a00`。内核 3.932 秒确认六个 UFS LUN 和 97 个块节点锁为只读，3.937 秒模块加载完成。五次采样确认 I²C `3-0055` 绑定 MM8013，电量 65%、4.044 V、24.2°C。原 TWRP 在试验前读到 65% 和 4.043 V。电量计输出 Charging，电流样本为 0、−43 与 −44 mA。ACK 没有本次 SMB5 充电控制和净充电验收。

内核 9.012 秒调用 bootloader 重启，电脑识别同机 A 槽 Fastboot。已恢复原 TWRP 并读回完整 `recovery_a`，SHA-256 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。`boot_a`、`misc` 和 `vendor_a` 的完整哈希也与既有基线一致。设备停在原 TWRP。原始 CDC SHA-256 `32c419340eba63e1811522d21657136a73d8b3be725af6951b77be4c7a194da4`，时间线 SHA-256 `3b060103d427d8abfc380956793b81c7055b2c1328de8fa718f1841775a44f19`，均位于镜像同目录的 `device/`。

## SMB5 充电回移的对象编译

DeepSeek 作业 `a3401c814133e66aa1101dfbe1b88300` 超时后留下 5 文件草稿。该草稿能应用，但隔离编译发现上游 v4 文本和草稿均缺 `USBIN_CMD_IL` 与 `USBIN_SUSPEND_BIT` 的定义。按同一驱动早期上游补丁和 Qualcomm 下游寄存器头核对地址及位号后补回，在固定 ACK、匹配 Clang 与 222 配置下通过 `power_supply_core.o` 和 `qcom_smbx.o` 的 ARM64 编译。该校验未构建完整内核或模块依赖闭包，也未添加板级充电节点和策略，不构成上机验收。两轮原始日志及补丁位于 `D:/capture/test-234-vendor-native-misc/`，编译后校验的合并补丁 SHA-256 为 `60eed01ce75147eed952c596f4daac87171b69fe48dbfd7b4ec9d9ca0d485f4f`。[早期上游补丁](https://lists.openwall.net/linux-hardening/2025/06/19/9) · [Qualcomm SMB5 寄存器头](https://android.googlesource.com/kernel/msm/+/4d487902957504a254a33c3d1ccf7302ed71597f/drivers/power/supply/qcom/smb5-reg.h)

## 241 同机充电保护核对

从同机 A 槽原 TWRP 只读导出实时 FDT 972,920 字节，SHA-256 `a7b7c1943a1594de7e765dcba859c68124cb27f1511c871dd3dd797bdd247c57`。原厂启用 PM8150B SID 2 的 `qcom,qpnp-smb5`。其 charger、battery interface、USBIN、Type-C 和 misc 子节点分别位于 `0x1000`、`0x1200`、`0x1300`、`0x1500`、`0x1600`。已保存同机 IRQ、IIO 通道、充电控制 GPIO、JEITA 配置、热降额表和二级充电器配置。原始 FDT、反编译及选项摘录位于 `D:/capture/test-241-smb5-board-audit/`。

同一主机口实测 VBUS 存在、`pc_port/online=1`、原厂 USB 输入约 478.8 mA。原厂生效的电池充电电压上限和电流上限 sysfs 分别为 4.450 V、3.000 A。电量 63%、温度 27.5 °C，电池净电流此刻为 0。原厂 DT 另含 4.490384 V 和 6.000 A 的配置字段。它们与当前生效值不同，因此不能当作 ACK 首轮上机设定值。

对象编译已通过的 SMB5 v4 回移在 probe 时会暂停输入、改限流参数、重配充电器并主动使能充电，且初始化表会关闭充电器自己的 watchdog。板级 DT 启用了 Lenovo JEITA，另有 16 级热降额、温度和超压中断，以及 SMB1390 相关的板级节点。回移目前没有实现或验证这些完整的板级保护。本轮不刷会重新配置充电的候选。下一次可以独立做 PM8150B 只读寄存器与状态位对照，先核实充电器、温度和 USB 输入读数，再验证完整保护链。电量计向 Android 报电量和 ACK 主动控制充电是两个验收项。[上游 SMB5 v4 行为](https://lore-kernel.gnuweeb.org/linux-pm/20260820-submit-qcom-smbx-send-v1-v4-0-818dabb2771e%40snyders.xyz/)
