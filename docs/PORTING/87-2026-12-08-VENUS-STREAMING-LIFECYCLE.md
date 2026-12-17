# 87 · Venus STREAMON 返回码、4K 队列与会话回收

2026-12-08 23:23–23:35（北京时间），`device-01`、A 槽、ACK 6.18.65 #15 与报告 82 的原生 UFS 镜像。启动、有效配置、镜像 SHA-256 和样片来源见[报告 82](82-2026-12-08-VENUS-DMAHEAP-PERSISTENCE.md)及[报告 85](85-2026-12-08-VENUS-RUNTIME-EFFICIENCY.md)。设备保持 Android 在线。本轮未重启或刷写。临时跟踪实例和设备端 strace 文件均在采样后删除。

## 复现范围

| 工作负载 | 结果 | 独立证据 |
| --- | --- | --- |
| H.264 1080p，既有 Surface 探针和 ioctl 跟踪 | 第一轮 240/240 + EOS，第二轮 239/240 + EOS | `Unexpected EOS, frames=239` |
| HEVC 4K，V4L2 ioctl tracepoints | 输出 184 帧后停滞，190/240 个输入已提交，输入 EOS 尚未送出 | CAPTURE 成功 QBUF 207 次、DQBUF 184 次，OUTPUT 成功 QBUF 190 次、DQBUF 186 次。tracefs 767/767，未丢事件。 |
| HEVC 4K，V4L2 + VB2 tracepoints | 独立一轮 240/240 + EOS | 2955/2955 条记录，`irq/280-venus` 产生 OUTPUT 与 CAPTURE 的 `vb2_buf_done`。后续失败轮在 STREAMON 即退出，未采到这两种回调。 |
| HEVC 4K，ioctl 与 runtime PM | OUTPUT STREAMON 偶发失败，实际错误码是 `EIO` | 同轮 video-codec 与 video-decoder 已进入 `RPM_ACTIVE`，对应 `rpm_resume` 成功。未观察到返回 `EIO` 的 runtime-resume 调用。 |

V4L2 QBUF/DQBUF 事件在 ioctl 处理成功处产生。4K 停滞轮在 ioctl 边界有 23 个 CAPTURE 入队差额，和单纯没有可提交 CAPTURE 缓冲的解释不符。它无法判断那些缓冲何时交给 HFI，也不能用成功轮的 VB2 回调替代停滞轮的观测。异常 EOS、解码中途停滞、输入 STREAMON 失败分别留档。[ACK V4L2 ioctl](https://raw.githubusercontent.com/aosp-mirror/kernel_common/c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/media/v4l2-core/v4l2-ioctl.c#L3286)

```text
VIDIOC_STREAMON(VIDEO_OUTPUT_MPLANE) = -1 EIO (I/O error)
aa00000.video-codec status=RPM_ACTIVE
rpm_resume ... aa00000.video-codec ret=0
aa00000.video-codec:video-decoder status=RPM_ACTIVE
rpm_resume ... aa00000.video-codec:video-decoder ret=0
Decode timed out, frames=184, inputRows=190/240, inputEos=false
```

## 源码收敛

[0018](../../patches/ack-61865/0018-media-venus-streaming-lifecycle.patch) 在 0012、0017 后应用。OUTPUT STREAMON 期间持有 runtime PM 引用，HFI 启动返回后再释放，避免把延迟休眠结果盖过启动结果。回收时累计前面步骤的失败，避免最后一步把早期错误清零。如果正常结束已使会话回到 `INST_UNINIT`，省去多余的 ABORT。收到明确的 ABORT 成功结果后，驱动会话回到可初始化状态。HFI 只在失败时记录命令和固件状态，保留错误码和限流。

这些是独立可核对的生命周期问题。尚未证明其中任何一项是本机丢帧、停滞或 `EIO` 的根因。健康路径的固件命令顺序和队列格式沿用既有实现。下一轮仍需取得首个失败的固件命令与状态，并捕获实际停滞轮的 `vb2_buf_queue`、`vb2_buf_done` 和 V4L2 ioctl。实际屏幕画面另行核对。

[宿主测试](../../scripts/los23/host/test-venus-streaming-lifecycle.py)用 ASan/UBSan 覆盖 OUTPUT 和 CAPTURE 启动、PM 获取/释放与负返回、正常结束、清理错误累积、ABORT 成功/失败、HFI 错误与超时。[0017 的原有 CSD 测试](../../scripts/los23/host/test-venus-decoder-csd.py)同时通过。当前构建机不可用，没有产生新的板端内核或模块，尚未刷入。状态为源代码和宿主测试通过，设备候选仍为 `PARTIAL`。
