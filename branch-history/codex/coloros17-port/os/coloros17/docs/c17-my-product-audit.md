# C17 `my_product` 刷新率与设备属性审计

已从目标 OTA 的 `my_product` 分区提取并核验镜像 SHA-256
`356659e4eb5901fc10a9a8c656d597bf553fc37390850b1807eb3a47db7614a0`。
该分区是 EROFS，创建时间为 2026-11-04 23:57:00，内容不能直接覆盖 TB371FC 的现有 product 组合。

## 目标配置

`/etc/refresh_rate_config.xml` 包含：

```xml
<refresh_rate_config version="20260107" ratemagic="8750R60_90_120">
  <config ipePencilRateId="3" maxrefreshsettings="3" inputMethodLowRate="false" ... />
</refresh_rate_config>
```

目标配置明确将手写笔档位指向 ID 3，并使用 `8750R60_90_120` 的来源设备刷新率模型。它没有提供 TB371FC 144 Hz 面板的直接配置。历史 C17 交接中的 `maxrefreshsettings="4"` 和 144 Hz 恢复逻辑来自另一份已修改的工作镜像，不能直接当作本次 OTA 原始值。

## 目标属性

`my_product/build.prop` 记录了：

- Oplus 产品系列为 `Pad`
- 产品号为 `24926`
- `ro.panel.pad_orientation=90`
- `persist.sys.recovery.input.rotation=ORIENTATION_270`
- WLAN 模块路径为 `qca_cld3_wlan.ko`
- Bluetooth LE Audio、stylus sleep 和多项 Oplus Pad 功能开关

这些属性可作为 ColorOS framework 行为参考。面板方向、刷新率档位和 WLAN 模块路径必须由 TB371FC 的实测硬件和 6.18 vendor 产物重新生成。

## 适配结论

1. 目标 `my_product` 的 Oplus Pad 功能配置有较高复用价值。
2. `ratemagic`、默认高刷档位和手写笔策略必须拆成 TB371FC overlay，不能复制 `8750` 标识。
3. 手写笔适配需要同时验证 ColorOS 原生策略、SurfaceFlinger 实际模式和 TB371FC 144/120 Hz 面板能力。
4. 当前只完成离线读取，尚无 ColorOS 17 实机验证。
