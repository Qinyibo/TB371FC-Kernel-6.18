# 音频证据

## 原厂 DTBO 里实际写了什么

`host-work/board-reference/dtbo-dts/port-dtbo.2.dts`：

- `fragment@55`：`qcom,num-macros = <4>`，`qcom,bolero-clk-rsc-mngr`
- `tx-macro@3220000`，compatible `qcom,tx-macro`
- `rx-macro@3200000`，compatible `qcom,rx-macro`，SoundWire master 基址 `0x3210000`
- `wsa-macro@3240000`，compatible `qcom,wsa-macro`，master 基址 `0x3250000`，`qcom,swr-num-dev = <2>`
- 四个 `qcom,wsa881x`：`0x20170211`、`0x20170212`、`0x21170213`、`0x21170214`
- `qcom,wcd938x-codec`，tx slave `0x1170223`，rx slave `0x1170224`，micbias 属性 `0x708`（1800）
- `fragment@56` 声卡 `qcom,model = "kona-mtp-snd-card"`
- `qcom,wsa-max-devs = <2>`，`qcom,wsa-devs` 却列了 4 个 phandle
- 前缀 `SpkrLeft SpkrRight SpkrLeft SpkrRight`
- `asoc-codec-names` 含 `msm-stub-codec.1`、`bolero_codec`

`qcom,audio-routing` 是一长串 kona-mtp 模板，里面有耳机 HPH 和 AUX。模板里有名字不等于这台平板焊了耳机座。麦克风路数要等 `/proc/asound` 和一次录音，不能从这串字符串点数。

同一文件里搜不到 `tfa9894` / `nxp,tfa`。

调节器、复位 GPIO、LPI pinctrl 在反编译结果里是 `0xffffffff`。没有合并后的 DTB，就不能填上游 `sm8250` 声卡所需的时钟和供电。所以本目录不提供 okay 的声卡。

## 和 TFA9894 候选的冲突

- `docs/PORTING/05-DRIVER-PORTING-MATRIX.md` 和 `13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md` 把 4×TFA9894、I2C `0x34–0x37` 写成候选，依据是 4.19 `techpack` 和 6.12 参考 `d157b927`。
- `scripts/build-tb371fc-linux618-audio.sh` 对 Linux `fd7cfd39` 做了 `BUILD_ONLY`，模块别名含 `nxp,tfa9894`。没有播放日志。
- 私有容器 `tfa98xx_QS.cnt` 的哈希在该脚本里是 `a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81`。文件不在本分支。

两套说法都留着。DTBO 支持 WSA881x + WCD938x。参考树支持 TFA9894。谁焊在板上，要看枚举到的 compatible 或芯片 ID。

## Android 侧已经发生的事

`docs/PORTING/42-2026-11-30-LOS23-TEST-076-MEMFD-ASHMEM.md`：`/dev/snd` 不存在，`media.audio_policy` 起不来。把 vendor 里的 ARM32 `audio.primary.default.so` bind 到原路径之后，策略服务注册，外放没有测。

test-154 到 test-156 的桌面记录没有再核对这个 so 是否还绑着。ACK `configs/tb371fc-ack61865-test121b.config` 有 `CONFIG_SND_SOC_SM8250=m`、`CONFIG_SND_SOC_WCD938X=m`、`CONFIG_SND_SOC_WSA881X=m`。没有证据表明这些 ko 在成功 initramfs 里。

## 五个层级现在卡在哪

1. Linux：没有声卡节点，`/dev/snd` 在 076 上不存在。最小方案是先清点，而不是重写功放驱动。
2. Android：076 的 stub 让服务通过。当前镜像要看进程 maps 里是不是仍是 `audio.primary.default.so`。
3. 四扬声器：四个 WSA 节点是 DT 事实；左右前后要低音量逐个听。
4. 麦克风：未测。
5. 保护：DTBO 里有 PA 的 thermal zone（`pa1`/`pa2`）。不要 disable。音量脚本从 1% 起，默认超过 5% 直接退出。
