# tests

保存离线检查和实机验证定义。编译或 HAL 枚举不能单独标记为设备验收。

在仓库根目录执行 `python3 -m unittest discover -s os/coloros17/tests -v`。测试覆盖 payload 解码、零块、校验失败、目标已存在、区间重叠以及增量操作拒绝。离线审计和实机状态分开记录。
