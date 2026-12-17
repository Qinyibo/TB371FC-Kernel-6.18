# Codex 交接 · 音频

## 1. 只读清点

```sh
adb push research/hardware-audio/scripts/inventory-audio.sh /data/local/tmp/
adb shell 'sh /data/local/tmp/inventory-audio.sh'
```

看三件事：`/dev/snd` 在不在，声卡名是什么，音频 HAL 的 maps 里是不是 `audio.primary.default.so`。

## 2. 按结果

| 观察 | 动作 |
|---|---|
| 没有 `/dev/snd` | 停。不要 insmod TFA，不要 insmod WSA。把这份清点交回来，下一步才是解 phandle |
| 有声卡 | 先读一遍含 protect、limit、temp 的控件数值，存档。再跑 `play-low-volume.sh 1`。人在旁边时才加 `TB371FC_AUDIO_PLAY=1` |
| HAL 是 stub 且声卡已在 | 不要删 stub，除非另有一份指向这张卡的 policy，并且可回退 |
| 声卡名里出现 tfa9894 | 停止 WSA 假设，把 `dmesg` 和 compatible 存档。仍然从 1% 开始 |
| 声卡名里出现 wsa881x 或 wcd938x | 停止 TFA 假设。四个 prefix 分四次 1% 短音，每次只开一路 |

## 3. 不要做

- 关闭功放保护、温度区、限幅。
- 把增益调到脚本拒绝的范围。
- 用设置里“媒体音量最大”当测试。
- 把 `kona-mtp` 路由字符串里的耳机座当成已经存在。

四声道映射、麦克风、Android 播放都排在“有一张真实声卡”之后。在那之前没有可编译的驱动补丁，这是缺 phandle 和缺芯片 ID，不是漏写代码。
