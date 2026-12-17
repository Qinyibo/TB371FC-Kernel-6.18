# Codex 交接 · 120Hz

## 顺序

1. 在**未改**的桌面上跑 `scripts/measure-refresh.sh`。若 `modes` 里已经有 120，停下来把文件存档，不要打补丁。
2. 确认面板是模块：`lsmod` 或 `/sys/module/panel_novatek_nt36523`。若是 builtin，先报告，不要秘密重编整份 Image。
3. 只重编 `panel-novatek-nt36523.ko`。优先打 **B**。A 做成第二份 recovery，测完即按 `ROLLBACK.md` 换回。
4. `modinfo` 的 vermagic、`srcversion` 记下来。用成功镜像的 `Module.symvers`。
5. cmdline 原样复制，必须还有 `mem=4608M`。
6. 点亮后先确认默认仍是 60，再切 120。

## Android 切换（候选 C / D）

不要写 `persist` 属性冒充成功。模式出现在 DRM 之后：

```sh
dumpsys display
```

找到 120Hz 的 mode id，再用该 id 切换。切完重跑 `measure-refresh.sh`。活动模式仍是 60，就是失败，即使设置里显示 120。

第一轮不要对面板写 `0xB3`。原厂 60 和 120 的 pen 命令相同。144Hz 不在本轮。

## 验收

- 60 与 120 都能在 `modes` 里看到。
- 120 的帧间隔约 8.3 ms，60 约 16.6 ms，各看数秒。
- 亮度滑块仍按 test-155 的 0..255 工作，不要重刷背光 ko。
- 触控若丢：记录“面板 prepare 之后 follower 有没有重载固件”，回退面板 ko，不要改触控源码。

## 失败

黑屏：回退 ko。若需要第二步，只把 120Hz 的 `vsync_start/end` 从 1916/1918 改成 OEM 的 1866/1868，vtotal 保持 2050，这是另一个单变量，不要和 B 的第一轮绑在一起。
