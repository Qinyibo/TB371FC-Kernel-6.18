# 120Hz 回退

只替换 `panel-novatek-nt36523.ko`。Image、内存 cmdline、背光模块、触控模块保持成功基线。

1. 保留一份未打补丁的 60Hz ko，文件名带 `panel-60hz-test123`。
2. A 或 B 任一失败：把该 ko 拷回 initramfs 的原路径，重刷**这一份**试验 recovery，不要动 test-156 原件。
3. 刷回后 `measure-refresh.sh` 应只看到 60。桌面仍要能亮。
4. 不要用 A（只有 120Hz）覆盖成功镜像。

vermagic 必须与正在跑的 `6.18.65-tb371fc-android16-firststage` 一致。对不上就不要 insmod。
