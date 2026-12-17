# TB371FC Linux 6.18 bottom-layer build

This release is a reusable Linux hardware-adaptation baseline. Android or
LineageOS source trees are optional consumers of its outputs.

## Kernel, modules and device tree

```sh
scripts/preview/build-preview.sh OUT_DIR CLANG_BIN FIRMWARE_DIR
```

The command builds `Image`, all configured modules, the TB371FC UFS DTB and the
ordinary-boot DTBO. It writes `SHA256SUMS` inside `OUT_DIR/kernel`. The firmware
directory must match `docs/preview/embedded-firmware.sha256`.

Prepare a new server from an extracted factory ROM with
`scripts/preview/prepare-bottom-layer.sh FACTORY_ROOT WORK_DIR MKBOOTIMG_DIR`.
It stages the vendor tree and firmware, extracts the first-stage ramdisk,
records `resource.sha256`, and audits the selected vendor tree without relying
on a historical `/hy-tmp` path.

## Boot and vendor-side package

The existing ACK 6.18.65 pack flow is exposed without a LOS dependency through
`scripts/preview/pack-bottom-layer.sh`:

```sh
scripts/preview/pack-bottom-layer.sh WORK_DIR OUT_DIR/kernel OUT_DIR/package
```

`WORK_DIR` is a caller-owned resource staging directory. It must contain the
toolchain, mkbootimg tools, base initramfs, rollback DTBO source, vendor tree,
sysroot and any restricted firmware listed in the resource inventory. The UFS
DTB is taken from the current kernel output
`arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-ufs.dtb`. The historical
`pack/latest/payload/board.dtb` is not a formal input. The script does not
fetch, delete or publish restricted resources.

The package flow emits the applicable `boot_a.img`, `dtbo_a.img`,
`vendor-ufs.raw`, module payloads and `SHA256SUMS`. It never writes `recovery_a`.
Use `SKIP_VENDOR=0` for the complete package. The selected input is
`vendor-pack/tree`; the duplicate `readback` view is retained only for audit.

## Android-facing reuse boundary

Camera, audio, Gatekeeper, Gralloc, sensor services, SELinux policy, VINTF
fragments and init files remain external vendor inputs when their source or
redistribution rights are unavailable. A future ROM integrates them at its own
vendor/product layer using the files and hashes in `vendor-pack.files.sha256`.
The public Codec2 V4L2 source under `android/c2-v4l2` is optional and can be
installed by any Android 16 or later Soong tree.

## Clean-workspace requirement

Clone the repository on a case-sensitive Linux filesystem, obtain the exact
external resources, verify each resource with its recorded SHA-256, and invoke
the two commands above. No path under `/hy-tmp` is required by the public
scripts. The original server remains a recovery source only.
