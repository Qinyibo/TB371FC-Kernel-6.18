# Codex 交接 · 蓝牙

## 现在就能做

在桌面成功镜像上：

```sh
adb push research/hardware-bluetooth/scripts/classify-bt.sh /data/local/tmp/
adb shell 'sh /data/local/tmp/classify-bt.sh'
```

保存输出。不要安装 `patches/peripherals/0002`。

## 分类之后

| 结果 | 下一步 |
|---|---|
| `KERNEL_NO_HCI`，dmesg 没有驱动 | 先找原厂 4.19 的蓝牙 dmesg 和 tty。拿到 tty 名之前不要写 DTS |
| dmesg 出现某个 `ttyHS*` 且驱动名是 `hci_uart`/`btqca` | 用**那个** tty 写一份只含 GPIO21、status 先 disabled 的补丁，单独 recovery。GPIO124 只记录，第一轮不要改它的 pinctrl |
| `HCI_PRESENT` 但设置不可用 | 不要改内核。查 `service list`、`dumpsys bluetooth_manager`、SELinux avc |
| 扫描有、配对没有 | 用户态。记录对方设备和一次 btmon 或 logcat，时间限制在几分钟 |

A2DP、BLE、HID 都走已经起来的 hci0。没有 hci0 时不做这三项。

固件只从已核对的私有 `qca/` 目录拷进 initramfs，不提交进 git。拷之前对一下文件哈希并写进实验记录。

## 明确停止条件

- 想用别的骁龙 870 的 UART 号或 GPIO。
- 想把 Wi-Fi 的 `wlan-enable` GPIO20 拿来当蓝牙复位。原厂复位是 GPIO21。
- 想关共存或关温控换取连接。
