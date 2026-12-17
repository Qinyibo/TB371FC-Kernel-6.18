# 蓝牙回退

现在没有启用补丁，成功镜像不用为蓝牙回退。

以后若 Codex 按新证据写了 UART 或平台节点：

1. 只回退那一个 DTB 或那一个 `hci_uart`/`btqca` 模块。
2. 不要回退 Wi-Fi dtsi，除非同一次包里两者绑在一起。那种包不符合本目录的要求。
3. 恢复后 `classify-bt.sh` 回到 `KERNEL_NO_HCI` 或试验前的类。
4. 保持 `mem=4608M` 和看门狗。
