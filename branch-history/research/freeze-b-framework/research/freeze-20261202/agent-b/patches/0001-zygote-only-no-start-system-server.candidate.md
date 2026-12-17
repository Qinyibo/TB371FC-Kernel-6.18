# 候选补丁 0001：Zygote-only（不带 --start-system-server）

**状态：候选，未在真机验证。不是根因修复。不要合入主线。**  
对齐依据：本套日志中 `init: starting service 'zygote'` 与 `AndroidRuntime: START com.android.internal.os.ZygoteInit`。本 box 无设备 Framework/init 源码树，下列 rc/脚本按 AOSP 常规 zygote 服务形编写，落地时必须先对设备上的 `*.rc` 做一次 `grep start-system-server` 再改路径。

配套流程见 `../ZYGOTE-ONLY-TEST.md`。

## 包装脚本（建议只放 `/data/local/tmp/tb371fc_zygote_wrapper.sh`）

```sh
#!/system/bin/sh
# CANDIDATE, unverified on device.
log -t TB371FC_ZO "ENTER wrapper up=$(cut -d' ' -f1 /proc/uptime) only=$(getprop debug.tb371fc.zygote_only)"
echo "TB371FC_ZO ENTER up=$(cut -d' ' -f1 /proc/uptime) only=$(getprop debug.tb371fc.zygote_only)" >/dev/ttyGS0

ONLY=$(getprop debug.tb371fc.zygote_only)
# "$@" 原为 app_process 参数。若 only=1，去掉 --start-system-server。
args=""
for a in "$@"; do
  if [ "$ONLY" = "1" ] && [ "$a" = "--start-system-server" ]; then
    log -t TB371FC_ZO "STRIP --start-system-server"
    continue
  fi
  args="$args $a"
done

log -t TB371FC_ZO "EXEC $args"
# 注意：实际 exec 路径以设备 rc 为准（通常 /system/bin/app_process64）。
exec $args
```

init 侧用一次性 `mount --bind` 或调试 rc 把 zygote service 的 `exec` 指到包装脚本；实验结束必须解除 bind 并 `setprop debug.tb371fc.zygote_only 0`。禁止直接改产品分区后不恢复。

自动恢复与标记格式见 `ZYGOTE-ONLY-TEST.md`，不要在本包装里自动重新加上 `--start-system-server`。
