# 音频故障树

| 假说 | 支持 | 反证 |
|---|---|---|
| H1 成功内核没有声卡，所以无声 | 076 没有 `/dev/snd`；之后的文档没写声卡 | test-156 没人再 ls `/dev/snd` |
| H2 HAL 仍是 stub，即使以后有声卡也走不出去 | 076 为了过 AudioService 绑了 default so | 同上，maps 未采 |
| H3 功放是 TFA9894，所以上游 WSA 驱动没用 | 6.12 参考和 cnt 文件 | 本机 DTBO 没有这个 compatible |
| H4 功放是 WSA881x，TFA 模块不该加载 | DTBO 四个 wsa881x + wcd938x | 没有 SoundWire 枚举日志，phandle 也没解析 |
| H5 保护或增益被关掉才能响 | 无 | 不允许用这个假说做实验 |

当前动作只验证 H1 和 H2。H3/H4 在 H1 的清点看到声卡或 I2C/SoundWire 设备之前不动驱动。

## 成功标准

- `/proc/asound/cards` 出现一张卡，而且不是只靠 stub so。
- `speaker-test` 在 1% 下人耳能听到，脚本没有写保护控件。
- 四个扬声器各自有一次 1% 的短音记录，位置写进实验笔记。
- 录音路径另一次，音量同样从低开始。
- Android 播放使用这张卡，`dumpsys media.audio_policy` 不再只因为 stub 而注册。

## 失败后

- 没有 `/dev/snd`：把清点文件带回来。下一步是合并 DTBO 与 ACK DTB，解出 phandle，而不是加载 `snd-soc-tfa98xx.ko`。
- 有卡但无声：停。不要关 thermal，不要把音量脚本改到 15% 以上。
- 只有一只喇叭响：记录是哪一个 prefix，不要复制别的 870 的 GPIO 去“补”另外三只。
