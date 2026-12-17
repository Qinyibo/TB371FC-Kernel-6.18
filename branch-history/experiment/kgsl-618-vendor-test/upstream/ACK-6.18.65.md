# ACK 6.18.65 固定输入

- 项目：Android common kernel
- URL：`https://android.googlesource.com/kernel/common`
- 固定 commit：`c22205f6c5bc5c483d45ffd8d39340a505976a2a`
- 工具链：Clang `r596125`，公开下载锁定见 `scripts/preview/fetch-public-tools.sh`
- 应用结果树：`26fcec53b66ea85a00aaf7f2bf4ace516fe69cb6`
- 获取方式：`scripts/third-party/kernel.py prepare <empty-destination>`，使用 detached checkout 和深度 1 fetch。

源码准备完成后必须满足 `kernel.py check`，源码树不能有未提交修改或未跟踪文件。
