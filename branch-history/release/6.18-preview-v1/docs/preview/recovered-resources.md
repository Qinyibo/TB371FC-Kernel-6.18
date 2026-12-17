# Recovered build resources

This inventory records resources found on the original build host on 2026-12-11. The host remains the source of restricted firmware and large build inputs. Credentials and private access details are intentionally excluded.

| Resource | Source path | Size | SHA-256 | Use | Publication status |
| --- | --- | ---: | --- | --- | --- |
| UFS preview boot image | `/hy-tmp/ack-61865-planA/ufs-pack/run-20261207-165636/transfer/boot_a.img` | 79,151,104 B | `c49c0dc20a118f9f108b112167f9e34c7c7962116901609c72bc2dd67376ae16` | Preview boot candidate reference | Keep outside Git |
| UFS preview vendor image | `/hy-tmp/ack-61865-planA/ufs-pack/run-20261207-165636/transfer/vendor-ufs.raw` | 506,511,360 B | `eff225ee88b105b41b2fb7438fb95cc19572d18eac942cf890cd17698455058a` | Preview vendor candidate reference | Keep outside Git |
| Vendor pack | `/hy-tmp/ack-61865-planA/vendor-pack` | approximately 3.7 GiB | directory manifest required before use | Vendor tree and restricted binaries | Keep outside Git |
| UFS pack history | `/hy-tmp/ack-61865-planA/ufs-pack` | approximately 59 GiB | directory manifest required before use | Historical boot/vendor candidates | Keep outside Git |
| HexagonRPC daemon | `/hy-tmp/ack-61865-planA/sensors/hexagonrpcd` | 593,064 B | `8f2d63d132588a69d63a66cc63bef047ab69dbd164de04a53375ab2ee40200d1` | SLPI sensor userspace | Source and build recipe required |
| SMB1396 PPS source | `/hy-tmp/ack-61865-planA/pps-stop-20261207.GaaBVn/tb371fc_smb1396_pps.c` | 24,351 B | `fb594fc1e058a909a23d302174946289b3430af32d9ce53f6d6925dc431d9053` | Charging driver provenance | Source is already represented in `kernel/` |
| Goodix fingerprint source | `/hy-tmp/ack-61865-planA/fp-src/tb371fc_goodix_fp.c` | 8,494 B | `564a61d96d1418d08551d5afa53213f0169275c05df67b359758cea94cff8c31` | Fingerprint diagnostic provenance | Source is already represented in `tools/` |
| Goodix diagnostic source | `/hy-tmp/ack-61865-planA/fp-diag.HRGETA/tb371fc_goodix_diag.c` | 5,169 B | `dbc68cb2dc3efc513cb19bafddf2d7cda2376c1934b5ab291f3f1731f3017e64` | Fingerprint diagnostic provenance | Source is already represented in `tools/` |

The original host was inspected without deleting or modifying its source data. Restricted firmware, vendor binaries, images, and build caches are not copied into this repository. Recreate a clean build by obtaining the listed resources from the recorded paths or by using the documented extraction procedure for the target device.

## Minimal restricted backup

The original host produced a private archive containing only the selected
`vendor-pack/tree`, first-stage initramfs, rollback image, selected firmware and
`resource.sha256`. It excludes the duplicate `readback` view and historical
build outputs.

`tb371fc-q00028-minimal-restricted-resources.tar.zst` is 387,273,977 bytes and
has SHA-256 `a9882802788bb789b42b4087d2984edb1240d2c36419082e26209112f70d3f39`.
The uncompressed staging directory is approximately 1.0 GiB with 2,619
manifest entries. This private recovery artifact must not be uploaded to
GitHub. After extraction, verify `resource.sha256` and run the pack script with
`SKIP_VENDOR=0`.
