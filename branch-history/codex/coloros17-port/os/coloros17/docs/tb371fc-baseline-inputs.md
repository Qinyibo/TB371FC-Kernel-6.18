# TB371FC 基线输入来源

ColorOS 17 适配复用已通过 LOS v3 实机验证的 TB371FC 输入。正式构建继续由 LOS 打包器生成，下面的文件只作为来源和哈希锚点，不复制成第二份维护副本。

## 生成入口

- vendor 和 first-stage fstab：`scripts/los23/native/pack-ack618-ufs-cloud.sh`
- fstab 生成位置：脚本中的 `fstab.tb371fc` 段，以及随后安装到 `vendor/etc/fstab.tb371fc` 的步骤
- ColorOS 适配层只应调用拆分后的生成逻辑，不能把 LOS 用户空间动作整体调用进来

## 已验证服务片段

| 文件 | SHA-256 | 用途 |
| --- | --- | --- |
| `init.tb371fc.audio.rc` | `10fe9d19890cd81bdddc8599f6e7a422d07f75926cd22e1f2120bb11ce3d92c5` | QS 音频启动入口 |
| `init.tb371fc.video.rc` | `2dad52838b796e28c2571f5210350e307ddb43a321cc78a915f194c7b0c1a5bc` | Venus/媒体启动入口 |
| `init.tb371fc.camera.rc` | `73f7e7f4cdcc2f196c58ef93f81b26a6bac5a20d667d1888c8151b270b91105f` | TB371FC 相机服务 |
| `init.tb371fc.power.rc` | `f16657320b9044fedcc584ac6557adf87e83f217fc9886a436c2e6b416f19923` | 充电与电源服务 |
| `init.tb371fc.usb.rc` | `a00acb4eef330012af2837d69c5d7350d9381cf5db81e36ec3c06ac7f41e51cc` | DWC3/Type-C 服务 |
| `init.tb371fc.fingerprint.rc` | `8fc2619656bb43f5a7ebe7131ad0599cb364dce099bff05e8fe32b39819184f1` | Goodix/QSEECom 入口 |
| `init.tb371fc.adsp.rc` | `e879cf1de278bdf52af102317a8e27042ef09110015fa1ab455e65ffff17db6e` | ADSP 服务 |

`fstab0` 的当前 LOS v3 对照哈希为 `b58ff939c1823ed35f4126782ed193d4c877963eb2ce2bdf0c6efb4b5bb9f6a2`。ColorOS 版本需要根据目标 system/framework 的挂载要求重新生成，并保留 TB371FC 的物理 UFS、metadata、userdata、AVB 和 recovery 约束。

## 复用规则

服务片段可作为 ColorOS vendor 生成器的输入。每次修改必须记录新哈希和触发它的 framework/HAL 需求。目标包的 SM8750 模块、Oplus 专属启动脚本和 `my_*` 挂载条目不得混入这些基线文件。
