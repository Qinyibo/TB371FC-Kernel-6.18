# test-152 · 首次取得 LineageOS 欢迎页截图

使用 151 已刷同机 recovery，保持相同 Image、DTB、initramfs、cmdline、TF 卡与诊断权限处理。通过认证 ADB 把这一轮 RAM `/data` 中的 `screen_off_timeout` 改为 `600000` 毫秒。未重新刷写。Recovery SHA-256 `c5711aad6a8abfd3512d5f10b2b75c4af11c812c5c9ad0562080e0ec0ee0ad91`。

- 441.29 秒读到 `sys.boot_completed=1`，认证 ADB 的 `screencap` 取得清晰的 LineageOS 欢迎页，Android 也记录了 `Displayed org.lineageos.setupwizard/.WelcomeActivity`。截图可确认渲染内容，物理屏与 Launcher 待验收。截图 SHA-256 `f46d0947b43affa2760618fe3f15699eebfd2a73178f17ef2cec4b5f06871e9f`。[欢迎页](../../evidence/los23/test-152-screen-timeout/lineageos-welcome.png)
- 内核 446.45 秒，`PowerManagerService` 仍报告 `Awake`，屏幕超时设置读回 600000，WindowManager 未覆盖。446.87 秒最后取得 ADB shell 响应。
- 447.096 与 447.113 秒记录两次双 DSI 命令；447.193 秒记录两个 DPU 欠载回调，快照仍没有排队。北京时间 14:58:25.330 诊断 USB 消失，14:58:29.252 同机回到 Fastboot。最后捕获的成功喂狗在 441.695 秒。

延长系统自动息屏时间未改变复位。Android 屏幕状态在最后一次可读采样时仍为 Awake。仍需识别两条 DSI 命令，并区分显示管线转换与系统复位请求。暂不将故障归因于普通息屏计时、快照任务或单次 PMIC 签名。[真机证据](../../evidence/los23/test-152-screen-timeout/)
