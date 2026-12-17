# 固件变体与可恢复性记录

正式底层构建使用与 Lenovo `TB371FC_CN_OPEN_USER_Q00028.1_U_ZUI_16.0.474_ST_241129`
匹配的 `a650_sqe.fw`。其 SHA-256 为
`c863ceac3a823af215205d7803776bfdc68098c2c2a5d2fd05b4aa77cd336b4b`，文件大小为
31,964 字节。它来自原厂 `vendor/firmware` 提取目录，恢复后放入构建资源目录
的根部，并由 `docs/preview/embedded-firmware.sha256` 校验。

原服务器 `vendor-pack/tree/firmware` 中存在另一份 31,632 字节文件，SHA-256 为
`b4c27420fd6a5c6b511b254cc0fad8cdd40eea38ceb3418f895a1084f4460487`。这份文件
属于历史 vendor-pack 变体。`docs/preview/vendor-pack.files.sha256` 保留它的实际
哈希，用于审计历史目录，不代表正式 Q00028.1 构建输入。

如果从合法原厂 ROM 重新提取出的文件不是 `c863…336b4b`，应停止该次正式打包，
先核对 `vendor/build.prop` 的指纹和 ROM 版本。不得通过改写清单来掩盖固件来源
不一致。私有备份可以放在 `private-blobs/firmware/qcom-q00028/`，该目录不会
提交到 GitHub。
