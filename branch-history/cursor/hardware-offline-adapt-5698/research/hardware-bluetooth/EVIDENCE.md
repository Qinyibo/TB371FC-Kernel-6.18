# 蓝牙证据

## 原厂 DTBO（本机 port-dtbo.2.dts）

`fragment@81` 的目标符号是 `vendor`（`__fixups__` 里 `vendor = ... /fragment@81:target:0`）。子节点：

```
bt_qca6390 {
    compatible = "qca,qca6390";
    qca,bt-reset-gpio = <&tlmm 0x15 0>;   /* GPIO 21 */
    qca,bt-sw-ctrl-gpio = <&tlmm 0x7c 0>; /* GPIO 124 */
    qca,bt-vdd-aon-supply = <&pm8150_s6>;
    qca,bt-vdd-dig-supply = <&pm8150_s6>;
    qca,bt-vdd-rfa1-supply = <&pm8150_s5>;
    qca,bt-vdd-rfa2-supply = <&pm8150a_s8>;
    qca,bt-vdd-asd-supply = <&pm8150_l16>;
};
```

电压属性（微伏，DT 声明，不是万用表）：

| 轨 | 原始值 | 微伏 |
|---|---|---|
| aon | `0xe7ef0` | 950000 |
| dig | `0xe7ef0`–`0xe86c0` | 950000–952000 |
| rfa1 | `0x1cfde0` | 1900000 |
| rfa2 | `0x149970` | 1350000 |
| asd | `0x2e2480`–`0x326a40` | 3020000–3300000 |

节点上**没有** `uart`、`current-speed`、`qcom,qca6390-bt`。所以不能假设和 Wi-Fi 共用 PCIe/MHI，也不能假设就是 uart6。

声卡上的 `qcom,wcn-bt = <1>`（fragment@56）是音频路由标志，不是控制器。

## 已有补丁，未证实

`patches/peripherals/0002-arm64-dts-qcom-add-tb371fc-keyboard-bt-sdcc2-probes.patch` 在 `uart6` 下挂 `compatible = "qcom,qca6390-bt"`，GPIO21 与原厂 reset 号相同，供电却用的是 Wi-Fi PMU 内部 LDO 名（`vreg_pmu_*`）。文件头写明来自同型号参考 `d157b927`。本仓库没有这份 DTB 的 HCI 真机日志。

Wi-Fi 扫描（`evidence/qca6390/2026-11-28-oem-bdf-scan.txt`）只证明 PCIe `17cb:1101` 和 ath11k。日志里没有 `hci0`。

ACK `configs/tb371fc-ack61865-test121b.config` 有 `CONFIG_BT_QCA=m`。这只说明能编模块，不说明桌面镜像加载了它，也不说明固件 NVM 在镜像里。`docs/PORTING/14-AI-WORKFLOW-AND-PROMPTS.md` 提到私有目录有 `qca/` 蓝牙固件，那些二进制不在本分支。

## 缺的证据（拿到之后才能写启用补丁）

在原厂 4.19 或当前 6.18 上只读采集：

1. `dmesg` 里绑定 `qca,qca6390` 的驱动名。
2. `hci0` 是否出现，以及它的 `bus`（`hciconfig` 或 `/sys/class/bluetooth/hci0`）。
3. 若是 UART：实际 tty 节点名，不要猜 HS0/HS1/uart6。
4. 固件路径（`rampatch` / `nvm`）和一次成功的版本字符串。
5. 与 Wi-Fi 同时开时的共存日志。没有这条之前，不要改 ath11k btcoex 参数。

当前 ACK 桌面镜像上先跑 `classify-bt.sh`。没有 hci0 就停在内核层。
