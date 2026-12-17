# 休眠回退

每一轮试验 recovery 都从成功镜像复制，cmdline 只少一个标记。

回到上一轮：把 cmdline 换回删除之前的那一版，DTB 和 Image 不动。

回到桌面基线：刷回 test-156 的 recovery 原件。不要用“把所有诊断参数一次性加回去”代替原 cmdline，因为原 cmdline 还没在仓库里。刷之前从设备上把当时的 `/proc/cmdline` 存下来。

试验中途若已经 `echo freeze` 且没有回来：等硬件看门狗。不要在 fastboot 里改除 recovery 以外的分区。
