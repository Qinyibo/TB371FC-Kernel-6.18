# 统一资源清单

私有资源包文件名为 `tb371fc-q00028-minimal-restricted-resources.tar.zst`。脚本不会读取旧绝对路径、历史 SSH 主机或未声明的构建目录。恢复后必须使用 `docs/resources/*.sha256` 和 `private-blobs/SHA256SUMS.txt` 校验。

```sh
python3 scripts/third-party/resources/recover.py --help
```

公开依赖由 `scripts/third-party/resources/fetch-qs-headers.sh` 按 `qs-aosp-pins.tsv` 获取。闭源固件、HAL 二进制和设备校准数据只能来自本机私有包或合法原厂固件。清单缺失、SHA-256 不匹配、Venus ELF 分段不完整时必须停止构建。

当前已登记的缺口是完整 Venus runtime 输入和 QS 音频树外依赖。恢复包内容不能推断为完整资源。
