# 固件与受限资源

- 资源包：`tb371fc-q00028-los-full-v3.tar.zst`，恢复入口为 `scripts/third-party/resources/recover.py`。
- 清单：`docs/resources/board-firmware.sha256`、`docs/resources/embedded-firmware.sha256`、`docs/resources/wlan.sha256`、`private-blobs/SHA256SUMS.txt`。
- 恢复：先校验归档成员和路径安全，再恢复 firmware/vendor tree，随后按清单逐项 SHA-256 校验。不得依赖旧 SSH 服务器或历史绝对路径。
- 状态：`BUILD_ONLY`。本机已完整回解 2741 项，详见[资源清单](../resources/README.md)。启动和功能验收按镜像单独记录。
