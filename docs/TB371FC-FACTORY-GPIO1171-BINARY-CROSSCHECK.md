# TB371FC: factory GPIO 1171 binary cross-check

Offline extracted and validated the compressed symbol stream (121,415 symbols) in the archived vendor-built TB371FC 4.19.157-perf+ #1 kernel payload, SHA-256 `ef9e7b5cdb9ef3c66977a04d6b6e21cf83e83f2f45476390c861827d1bb1cf0f`. The other locally archived 4.19.325 #50/#53 images are local builds, not direct manufacturer builds. The inspected vendor audio module advertises 4.19.231-perf+, so do not equate its shipped environment with this archived 4.19.157 kernel. The vendor version and static binary evidence should be kept separate.

Addresses below are offsets in the decompressed ARM64 Image, not runtime virtual addresses:

- `kona_pinctrl_probe` at 0x55a428 calls `msm_pinctrl_probe` at 0x5553a8 with `kona_pinctrl` at 0x1718e50. The latter has 180 (0xb4) at offset 44, which the probe loads and copies into `gpio_chip.ngpio`. The probe writes -1 at 0x5555c8 to the GPIO base field, then calls gpiolib at 0x555728.
- `gpiochip_add_data_with_key` at 0x55b428 starts negative-base allocation at `1280 - ngpio` and walks the existing GPIO list. Therefore if Kona is first, its base is 1100 and global 1171 resolves to local 71.
- Concrete init ordering: PDC at initcall 1, Kona driver at 3, default OF platform population at 3s, PMIC GPIO and SMP2P at 6. Kona calls `platform_get_irq`, `devm_pinctrl_register` and `irq_find_matching_fwspec` before `gpiochip_add_data_with_key`, so source ordering alone still does not prove the runtime probe never deferred.
- Same-device 6.18 GPIO71 was previously measured as raw high without changing direction or bias. This points to QS if the stock mapping is 1100+71. It is not a same-unit stock successful selection or a clearance to energize the TFA9894s.

The shortest confirming evidence is an already-running stock boot of this unit providing read-only gpiochip metadata (label/base/ngpio) and the successful—not fallback—TFA speaker-ID read. GPIO_SYSFS is enabled and DEBUG_FS disabled in this archived kernel configuration. No partition, pin state, amplifier register or calibration storage was changed while collecting this note. Guarded S32 digital playback continued on the 6.18 image.
