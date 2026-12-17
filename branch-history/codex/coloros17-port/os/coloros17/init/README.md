# init

保存 TB371FC 专用 init 片段和服务启动顺序。目标包的 Qualcomm/Oplus rc 仅作接口参考。

`init.tb371fc-ufs.rc` 安装到候选的 `/system/etc/init/`。唯一职责是接入
`late-fs`，沿用已验收 LOS 系统 `init.tb371fc-native.rc` 的
`mount_all /vendor/fstab0 --late`。两边的 `init.rc` 均在 `late-fs` 启动
early HAL，并在该事件之后触发 `post-fs-data`。

`/vendor/fstab0` 由 TB371FC vendor 提供，LOS v3 对照文件 SHA-256 为
`b58ff939c1823ed35f4126782ed193d4c877963eb2ce2bdf0c6efb4b5bb9f6a2`。
集成时应核对 `ro.hardware=tb371fc` 的实际导入链，确保常规启动只有一处
`mount_all --late` 挂载 userdata。回退时从系统适配清单移除此文件。
