# 蓝牙候选

只有 `bt-qca6390-oem.dtsi`：原厂电压、GPIO、供电符号，`status = "disabled"`。

没有 okay 节点，没有 uart 节点。启用补丁要等 `classify-bt.sh` 和原厂 tty/驱动名。

状态：静态检查通过。编译通过：否（没有驱动改动可编）。真机待验收：分类脚本还没在桌面镜像上跑。
