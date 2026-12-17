# 提米线索复核与 281 USB R2

**验证边界**：R2 为离线候选，未刷到实验机。整包 R1 的 boot 中，vendor 两处普通开机赋值已经指向 `a600000.usb`，但实际 system 中 `init.tb371fc-test-adb.rc` 在 FunctionFS ready 时仍取 `sys.usb.controller`，依赖属性已及时被正确写入。R2 只把本设备诊断 gadget 的这一次绑定明确指向经过同机验证的主线 UDC `a600000.usb`，保留原 ready 条件、现有 g1 规则、VID/PID、adbd 授权和刷入流程。不预置主机公钥，不强制 TCP ADB，不引入同时手动抢占 UDC 的步骤。冷启动与熄屏仍需分别上机验收，尤其须检查 g1 和 tb371fc-diag 是否争用相同 UDC。

| 线索 | 核对 | 是否在这一版改 |
|---|---|---|
| 4.19 与 6.18 UDC 路径 | 真机协作记录 4.19 `a600000.dwc3`，6.18 `a600000.usb`；直接绑定在协作镜像上验证为可写入，但协作报告有线仍为 PARTIAL。 | **改** Android 诊断 RC，补齐 R1 只改 vendor 的缺口。不改 Linux 节点名。 |
| 息屏 DRM/DSI | 故障轮第二次面板与触控关闭 46.917452 s，最后内核记录 47.568384 s，双断估计 48.122 s。此前四轮正常回退都是 ADB 指令成功后才掉 CDC。没有系统 suspend、pstore panic 或重枚举证实根因。4.19 的下游 D144/D142/D161 可作关停/偏置/通知顺序参考，不能直接搬。 | **加独立取证脚本，不改 DRM 驱动**。先亮屏 90 秒，再保持系统唤醒只灭屏，最后测试真的 suspend。已枚举后双断另列。 |
| 四扬声器 WSA/TFA | 原厂同机 FDT 的 I2C 0x884000 控制器下四颗 TFA 地址 34/35/36/37，reset GPIO 115/117/118/116。四个 WSA881x 节点存在不证明实际声路。281 第 6／7 轮 PAS 已注册但固件读取 `ENOENT`，未证实 running，没开启功放。 | **不启 WSA，不盲开 TFA，不换声学容器**。下轮要隔离早期固件可见性，首先证实 ADSP running，再查 PCM、DAI 和 QS/YC。 |
| NB7VPQ904M / PS5169 | 原厂 ZUI 实测 config：NB7 关闭、PS5169 内建；smith-dog v2.2 NB7 内建。另一个 6.12 DTS 声明 NB7，不等于 281。281 运行 FDT 无 NB7 节点，当前 DWC3 gadget 限 USB2，不能用 SuperSpeed redriver 推断 ADB/CDC 双断。 | **不添加 NB7，不移植 PS5169**。以后另做 Type-C 翻面、USB3 与 DP 路由识别和实际绑定，和 USB2 ADB 隔离。 |
| 4.19 配置继承 | 已比较同机原厂实测 IKCONFIG 与 smith-dog #789：169 个符号值不同。Goodix Berlin 等多编入，并非同样板级器件已绑定；不能把 4.19 Kconfig 整套倒进 6.18。 | **不批改配置**。相关证据已存参考文档，按运行 FDT、内核绑定和对应代码逐项移植。 |

### USB 现场判据

先固定 281 R1/R2 的配对 system 和两个 boot，禁止混版本。亮屏测试记录启动时间、Windows VID/PID、有线 `adb devices -l` 和设备上的两处 UDC 的值：出现 `unauthorized` 是等待机主确认，不是内核没绑定；只看到充电也不是 ADB 证据。脚本 `capture-usb-awake-sleep.sh` 只读取状态，并写设备本地临时日志。已授权 Android shell 下可在断开 ADB 前通过 `nohup` 使用它，重连或同机独立 recovery 可读时再提取。脚本不会设置屏幕状态、PM 策略、锁屏或 USB 属性，也不抓个人信息。先不改屏幕时间；如采集期间完整系统重启，记录 boot 边界，不把缺样本当恢复成功。

参考：协作分支提交 05376fb；[281 参考文档](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/84b10ce373c59314be63cb83eb5dab99f76dadcd/docs/PORTING/TB371FC-281-SUSPEND-AUDIO-USB-REFERENCES.md)；[原厂和 smith-dog 逐项配置审计](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/76333b3e79813d60bcfba29a798330ff815e22e9/docs/PORTING/TB371FC-ZUI16-SMITH-CONFIG-AUDIT.md)。
