# C208 与 AOSP 17 的兼容性取证

从统一构建说明中的实机 VINTF 目录和同轮 running.config 开始。先确认所采 boot、vendor、system 与输入匹配。以下命令在此目录运行，输出使用新路径。只采服务注册表，不唤醒按需服务。不要把原始采样提交到源码仓库。

```sh
set -euo pipefail
check=../../../../kernel/unified/check-c208-vintf.sh
python3 -B capture-services.py --serial "$SERIAL" "$SNAP"
bash "$check" "$META" "$CONFIG" > "$LOG" 2>&1
```

当前组合返回 65。保留非零退出码和完整原始日志。以下是独立的失败分析，不能用作兼容性通过判定。

```sh
python3 -B audit_c208.py "$LOG" "$META" "$SNAP" "$TABLE"
python3 -B stage-supplicant-c208.py "$META" "$SNAP" "$WORK"
bash "$check" "$WORK" "$CONFIG" > "$NEW_LOG" 2>&1
```

若对照仍不兼容，单独运行 `python3 -B audit_c208.py "$NEW_LOG" "$WORK" "$SNAP" "$NEW_TABLE"`。第二张表复用旧设备的运行状态，只衡量离线声明差异。脚本只接受这版 checkvintf 的未覆盖列表，package_xml 是同包候选路径。HIDL 只把 alive 计为运行，AIDL 按完整服务名匹配。两次未观察到注册也不能证明可以删掉服务。

## 结果与保留边界

- 同一次启动分别在 19104 和 19910 秒附近采样。两次分类表逐字节相同。设备 48 项包含 26 个运行的 HIDL、17 个未观察到的 HIDL 和 5 个未观察到的 AIDL。仅统计 android.hardware.* 注册包时，Binder 18 类、HIDL 7 类，media.c2 重叠。不统计厂商私有包或把版本继承计为多种功能。
- 仅在独立的元数据副本排除锁定的 manifest/manifest.xml。它包含旧的标准和 QTI 两个 supplicant HIDL 声明，原生 IWifi/default 与 ISupplicant/default 各有唯一 AIDL 实例。保留其他 55 份文件，包括两个 AIDL 清单。未覆盖项仅减少 ISupplicantVendor/default。两组均有 Sepolicy version 30.0 不匹配。禁止直接抬版本或放宽框架矩阵。
- 真机没有修改。旧 mutualex 是 oneshot 且包含 ISupplicant 1.0 字符串，wifilearner 是独立服务。须确认实际消费者及串联影响，再做产物迁移和联网回归。旧版 vendor 的 HAL 路径名称不能用来推断实现。
- memtrack 1.0 为活动进程，映射的 memtrack.kona.so 使用 /sys/class/kgsl/kgsl/proc/%d，实机缺少 KGSL。AOSP 17 的示例 Memtrack.cpp 返回 virtio_gpu 和 EX_UNSUPPORTED_OPERATION，不可当真机替代。MSM 的 /proc/PID/fdinfo 存在重复 drm-client-id，必须核实共享缓冲、常驻与映射的统计口径，不能直接累加，也不能把总分配当作私有驻留。
