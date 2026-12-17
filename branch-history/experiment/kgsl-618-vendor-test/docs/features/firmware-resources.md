# 固件与受限资源

- 资源包：`tb371fc-q00028-minimal-restricted-resources.tar.zst`，恢复入口为 `scripts/third-party/resources/recover.py`。
- 清单：`docs/resources/board-firmware.sha256`、`docs/resources/embedded-firmware.sha256`、`docs/resources/wlan.sha256`、`private-blobs/SHA256SUMS.txt`。
- 恢复：先校验归档成员和路径安全，再恢复 firmware/vendor tree，随后按清单逐项 SHA-256 校验。不得依赖旧 SSH 服务器或历史绝对路径。
- 当前缺口：完整 Venus `venus.mdt`/分段输入和 QS 音频树外依赖未完成恢复。恢复成功不能自动表示设备可启动。
- 状态：`BLOCKED`，缺口必须在构建清单中显式列出。
