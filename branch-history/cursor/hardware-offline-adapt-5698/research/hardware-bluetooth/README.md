# 研究线 B · 蓝牙

控制器在原厂 DT 里是 `qca,qca6390`，挂在 `vendor` 下面，不是 Wi-Fi 那条 PCIe。Wi-Fi 能扫描不能证明蓝牙。

本目录**没有**可启用的驱动补丁。`patches/peripherals/0002` 把 `qcom,qca6390-bt` 放在 `uart6` 上，那是同型号 6.12 参考的上游写法，仓库里没有本机 HCI 成功日志，不能当第一候选。

| 交付 | 状态 |
|---|---|
| `scripts/classify-bt.sh` | 静态检查通过。真机待跑。能分开“没有 hci0”和“hci0 已在但 Android 服务不在” |
| `PATCHSET/bt-qca6390-oem.dtsi` | 静态检查通过。节点 `disabled`。不是启用补丁 |
| 最小启用补丁 | 未写。缺传输端口的真机证据 |

基线 `8f48f0aa52045b3bf647cfa6a80cf779d55e0e05`。不要为了蓝牙去改 Wi-Fi dtsi 的 GPIO20。
