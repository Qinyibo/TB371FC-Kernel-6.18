# Factory resource recovery record

The recovered vendor metadata identifies the factory source as:

| Field | Value |
|---|---|
| Manufacturer | Lenovo |
| Device | TB371FC / TB371FC_PRC |
| Market | PRC, open |
| ZUI version | 16.0.474 |
| Vendor incremental | `TB371FC_CN_OPEN_USER_Q00028.1_U_ZUI_16.0.474_ST_241129` |
| Build fingerprint | `Lenovo/TB371FC_PRC/TB371FC:14/UKQ1.231222.001/ZUI_16.0.474_241129_PRC:user/release-keys` |
| Vendor build time | 2024-11-29 19:33:39 CST, UTC 1732880019 |
| Vendor partition evidence | `vendor-pack/tree/build.prop` from the recovered staging tree |

The former build server contains the following actual inputs used by the last
successful package. These are integrity references, not public distribution
artifacts.

| Input | SHA-256 |
|---|---|
| `base-payload/initramfs.cpio.gz` | `cef709d79db27683dcb57e13ca69730f41aa850bcf426c9e7be1bbfba961fdd8` |
| `inputs/recovery-a-full-rollback.img` | `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7` |
| `vendor-pack/vendor-planA-full.raw` | `fc279b1349bff8f54333c9e0da5d088a7ceedd273b8e62ce04e0f2fb30f91080` |
| `vendor-pack/vendor.tar` | `8f02d41196eb37de71be2a20d560527c79860ea575f09f3095032092ec1d1313` |
| `adsp-fw/tfa98xx_QS.cnt` | `a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81` |
| `fw-embedded/a650_gmu.bin` | `df79fa8482fcc7587bb239b9c9e2b24bce4729893b990fe3f82b30da8175b01c` |
| `fw-embedded/a650_sqe.fw` | `c863ceac3a823af215205d7803776bfdc68098c2c2a5d2fd05b4aa77cd336b4b` |
| `wlan-fw/ath11k/QCA6390/hw2.0/amss.bin` | `a7ccba4e5543af288b228527e75048fb3045fbb74d1a1f3c72284abc4fd57347` |
| `wlan-fw/ath11k/QCA6390/hw2.0/board-2.bin` | `9cbc5ea36825d410f1013f0c6feca5a53757123c430f84ff03e3e1ecc7b8bf39` |
| `wlan-fw/ath11k/QCA6390/hw2.0/m3.bin` | `1921d25edb52f90a7a0acc7275861e14399f904d579aae9f7ab1c4d28533fad6` |

## Source partition and extraction method

The vendor build fingerprint is read from the factory `vendor` partition. The
firmware files are extracted from the factory `vendor` firmware directories,
with Qualcomm remoteproc firmware normally under `vendor/firmware`, and WLAN or
Bluetooth firmware under their corresponding `vendor` subdirectories. The
Android initramfs is extracted from the factory `boot` or `vendor_boot` image
with AOSP `unpack_bootimg.py`. The stock DTBO table is taken from the factory
recovery/boot image that contains `recovery_dtbo`.

The repository now includes
[`extract-factory-resources.sh`](../../scripts/preview/extract-factory-resources.sh),
which stages these inputs from user-provided factory images or already
extracted partitions and writes a complete `resource.sha256` manifest. It does
not download or redistribute Lenovo proprietary images.

## What remains restricted

The recovered server does not contain the original Lenovo OTA archive or a
public download URL. It contains the extracted vendor tree and derived images,
but those derived files cannot establish the original OTA filename or prove
that every file came from one public package. Therefore the exact public ROM
download URL remains unresolved. The identified build fingerprint and the
resource hashes are sufficient to match a legally obtained factory package.

`vendor-pack` also contains derived packaging files and source-owned changes.
The full directory is not copied into GitHub. Source-owned changes belong in the
repository, while proprietary binaries remain in the user's private backup and
are verified with the recorded hashes.

## `a650_sqe.fw` variant decision

Two files with the same basename were recovered. The Q00028.1 factory firmware
at `fw-embedded/a650_sqe.fw` is 31,964 bytes and hashes to
`c863ceac3a823af215205d7803776bfdc68098c2c2a5d2fd05b4aa77cd336b4b`. The
older `vendor-pack/tree/firmware/a650_sqe.fw` and its readback copy are 31,632
bytes and hash to
`b4c27420fd6a5c6b511b254cc0fad8cdd40eea38ceb3418f895a1084f4460487`.

The Q00028.1 file is the formal build input and is the value recorded in
`embedded-firmware.sha256`. The smaller file remains a legacy vendor-pack
variant. It must not silently replace the formal firmware. A private copy of
the formal file can be kept under `private-blobs/firmware/qcom-q00028/` and is
ignored by Git.
