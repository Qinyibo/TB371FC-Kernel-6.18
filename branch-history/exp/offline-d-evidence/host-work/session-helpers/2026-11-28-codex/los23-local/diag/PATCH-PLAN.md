# 最小补丁草案（test-082 已按此构建出候选，见 TEST-082-DIAG-CANDIDATE.md）

> 更新：test-082 候选已按本文件的思路构建完成（镜像 sha256
> `b3c44e23…d2eb`），beacon 升级为 test-082.1（2 s 节奏、kmsg 仅 level 4、
> 最后喂狗时间、TF 兜底）。构建脚本：`diag/build-test-082.sh`。

对象：`docs/EVIDENCE/NO-ADB-DIAGNOSTICS.md` 的落地改动。
原则：**只加一个后台进程 + 一个 init 服务定义 + 两行打包拷贝**；不改 gadget 组成、
不改 cmdline、不改内核、不重建 recovery、不碰 UFS / 固件分区 / Fastboot 回退。

所有片段都是**草案**：本轮没有应用到任何构建树，也没有生成镜像。

---

## 1. 要改哪些文件

| # | 文件 | 改动 | 新增行 | 风险 |
|---|---|---|---|---|
| 1 | `scripts/tb371fc-linux618-diagnostic-init.sh` | UDC 绑定成功后拉起 beacon | +7 | 低；只在 gadget 已经可用时执行 |
| 2 | `host-work/session-helpers/2026-11-28-codex/los23-local/los23-pack-local.sh` | 把 beacon 拷进 initramfs 文件表 | +2 | 低；只多一个 3 KB 文件 |
| 3 | `host-work/session-helpers/2026-11-28-codex/los23-local/diag/tb371fc-diag-beacon.rc` | 新增（Android 侧服务定义） | 新文件 | 低；`disabled` 由属性触发 |
| 4 | C 线 vendor 打包 | 把 `los23-diag-beacon.sh` 装到 `/vendor/bin/`、`.rc` 装到 `/vendor/etc/init/` | 2 条拷贝 | 低；SELinux 见 §4 |
| 5 | A 线 autoconfig 脚本 | 结束时写 `/run/tb371fc/autoconfig.result`（七项 `NAME=RC`） | 接口约定 | 无（A 线自己实现） |

**不改**：`configs/*`、`cmdline`、gadget 的 function 列表、`recovery` 分区布局、
任何 UFS 分区、`tb371fc-r108-source-handoff.sh`（握手协议不变）。

## 2. initramfs：UDC 绑定后启动（文件 1）

插入点：`scripts/tb371fc-linux618-diagnostic-init.sh` 第 99 行之后

```sh
write_attribute "$gadget/UDC" "${udc##*/}"
log "CDC ACM bound to ${udc##*/}"
```

新增：

```sh
if [ -x /bin/los23-diag-beacon.sh ]; then
    TB371FC_DIAG_STATE=/tmp \
    TB371FC_DIAG_FALLBACK=/tmp/tb371fc-diag-beacon.log \
        /bin/los23-diag-beacon.sh >/dev/null 2>&1 &
    printf '<6>TB371FC_DIAG_BEACON_STARTED pid=%s\n' "$!" > /dev/kmsg
else
    printf '<4>TB371FC_DIAG_BEACON_MISSING\n' > /dev/kmsg
fi
```

说明：在 initramfs 里 `/run` 可能还不存在，所以显式把 `STATE_DIR` 指到 `/tmp`；
`/data` 也还没挂，fallback 落在 `/tmp`。Android 起来后由服务定义接管（文件 3）。

## 3. 打包：把脚本放进 initramfs（文件 2）

`los23-pack-local.sh` 里 `prepare*` 分支，紧接 NCM 那一行之后：

```sh
cp -- "$helper_dir/los23-ncm-gadget.sh" ncm-gadget.sh
+cp -- "$helper_dir/diag/los23-diag-beacon.sh" diag-beacon.sh
```

文件表（与 `file /init init 0755 0 0` 同一段）加一行：

```
+file /bin/los23-diag-beacon.sh diag-beacon.sh 0755 0 0
```

代价：initramfs 增加约 3 KB（gzip 前），对 recovery 容量无实质影响。

## 4. Android 侧服务（文件 3 + 文件 4）

把 `diag/tb371fc-diag-beacon.rc` 装到 `/vendor/etc/init/tb371fc-diag-beacon.rc`，
把 `diag/los23-diag-beacon.sh` 装到 `/vendor/bin/los23-diag-beacon.sh`（0755）。

- `class core` + `disabled`，由 `sys.usb.ffs.ready=1` 或 `sys.boot_completed=1` 触发；
  两个触发都 `start`，init 对已运行的服务是幂等的。
- 脚本自带 pid 文件互斥，initramfs 里的实例还活着时，Android 实例会直接退出，
  不会产生双份流。
- **SELinux**：`seclabel u:r:shell:s0` 只适合当前 permissive 诊断轮；若改 enforcing，
  需要给 beacon 一个允许写 `ttyGS0` 和读 `/sys/class/watchdog`、`/config/usb_gadget`
  的域（或允许 shell 域），否则写会失败并降级到 kmsg。见方案文档 §6 风险 1。

## 5. AUTOCONFIG 接口（文件 5，A 线实现）

采集侧只读文件，不执行任何命令。约定：

```
# /run/tb371fc/autoconfig.result   （fallback: /data/vendor/tb371fc/autoconfig.result）
allocator=0
mapper=0
mesa=0
composer=0
minigbm=0
audio=1
lights=1
```

- 一行一项：`NAME=RC`，`RC=0` 成功，非 0 失败；`#` 开头忽略。
- beacon 输出：`AUTOCONFIG total=7 ok=5 fail=2 items=allocator=0,...,lights=1`。
- 文件不存在时输出 `AUTOCONFIG unavailable (no result file)`，**不静默**。
- 七项名称由 A 线最终名单决定，beacon 不写死名称，只统计与透传。

## 6. 应用顺序（给 C 线）

1. 打文件 1、2 的补丁 → `los23-pack-local.sh prepare*` 生成新的 initramfs。
2. 文件 3、4 随 vendor 候选一起打包（A 线 vendor-graphics 或 076 vendor + overlay）。
3. 只构建**诊断候选**，不刷写；由 ChatGPT 一次性审查后再上机。
4. 回退：不装 `.rc`、不打文件 1/2 的补丁即回到当前行为；已刷候选的 Fastboot 回退路径不变。

## 7. 离线检查（本轮已做）

- `bash -n los23-diag-beacon.sh`：通过（WSL bash，POSIX 语法）。
- WSL 实跑 2 个 tick：`DIAG_READY` / `BEACON` / `WDT` / `PROC` / `USB` / `AUTOCONFIG` /
  `DIAG_STOP` 全部按预期输出，`link=ok`。
- `los23-diag-verify.py --self-test`：通过；对上面实跑输出解析正确
  （9 行、487 B、GFX 因只跑 2 tick 而报 MISSING，符合预期）。
