# 120Hz 补丁说明

夹具 `panel-mode-60hz.fixture.c` 是 test-123 之后的模式块，不是完整驱动。

`A-fixed-120hz-test122-timings.patch` 和 `B-dual-60-120.patch` 由 `diff -u` 生成。真实 C 文件里这个结构体周围还有别的行时，补丁会拒绝应用。拒绝就停，把当时的模式块贴回来，不要手工凑时序。

`mode-120-only.fixture.c` 和 `mode-dual.fixture.c` 是打完补丁后的期望文本。

状态：静态检查通过。编译通过：否。真机待验收。
