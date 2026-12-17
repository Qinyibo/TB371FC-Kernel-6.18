# vendor-pack audit

## Source-owned versus restricted inputs

Kernel modules, DTS, Kconfig, charging/display/touch drivers, public helper
programs and the Codec2 V4L2 source are source-owned and remain in the
repository. Camera, audio, fingerprint, sensor, gralloc and QTI HAL ELF files
are restricted factory binaries. Factory init rc, VINTF and SELinux files are
preserved in the private vendor tree because their source or redistribution
rights were not recovered. Firmware, DSP payloads, signing material and
prebuilt vendor modules remain outside GitHub with file hashes.

The audit was run on the original build host on 2026-12-11. The source data was
read without deleting or modifying it.

| Item | Result |
| --- | ---: |
| Files in `vendor-pack` | 5,214 |
| `tree` files | 2,607 |
| `readback` files | 2,601 |
| Total bytes | 3,913,850,000 approximately |
| Source/config-like files | 656 |
| Firmware-like files | 154 |
| Kernel modules | 88 |

The complete file-level SHA-256 manifest is
[`vendor-pack.files.sha256`](vendor-pack.files.sha256). Paths in that manifest
are relative to the vendor-pack root. The `tree` and `readback` directories are
two staging views and must not both be installed. They are not byte-identical.
The `tree` view contains six additional files and different Bluetooth/init
entries, so the product candidate must select one view after comparing exact
build and device evidence. The raw vendor images,
`vendor.tar`, firmware, proprietary HALs and credential-bearing build inputs stay
outside the repository.

The pack contains runtime artifacts for camera, audio, gatekeeper, fingerprint,
composer/gralloc, sensors, init, SELinux, VINTF and Codec2. It does not contain
redistributable source for those proprietary services. The public branch therefore
integrates the kernel drivers and the public Codec2 V4L2 source, while the
remaining userspace pieces are declared as external, hash-checked inputs.

The generic `tb371fc-soong-23.0/matched` tree on the source host was also checked.
It is a general Lineage/PHH Android tree and did not contain a complete TB371FC
device/vendor product implementation. It cannot be treated as a recovered product
tree for this release.
