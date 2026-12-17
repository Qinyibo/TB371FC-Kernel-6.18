# Codex 交接 · 内存

本线禁止恢复全部内存。禁止改成功镜像的 `mem=4608M`。

## 先做

```sh
adb push research/hardware-memory/scripts/audit-readonly.sh /data/local/tmp/
adb shell 'sh /data/local/tmp/audit-readonly.sh'
python3 research/hardware-memory/scripts/mem_cap_math.py
```

只读脚本若退出 3，说明这不是桌面成功启动，停止。

## 若要做最小对照

另做两份 recovery，Image 与 test-156 相同：

1. cmdline 仅 `mem=4608M` → `mem=4696M`
2. 只有 1 进了桌面，才做 `mem=4697M`

每份都保留看门狗和 `console=ttyGS0`。锁死就回 test-156，不要加到 `mem=5120M`。

dmesg 里的 Early memory 最后一行若和脚本预测差超过 2 MiB，停止并把原文存下来。预测假设在这段银行里 `mem=` 每增加 1 MiB，截止地址也增加 1 MiB（test-140 的 5120M 与 test-148 的 4608M 相差 512 MiB，截止地址同样相差 512 MiB）。

不要提交 iomem 全量日志，只保留最高几行和 Early memory 那一行。
