# Integration status — 2026-12-11

| Area | Release branch state | Evidence or remaining dependency |
| --- | --- | --- |
| ACK 6.18.65 kernel, DTS and modules | Integrated | `scripts/preview/build-kernel.sh`, existing kernel build hashes |
| NT36523 panel follower and stylus | Integrated | Source commit `f50855946`, module build evidence `580a3a27e` |
| SMB1396 and CTN730 | Kernel sources and Kconfig present | Full product module packaging still depends on the Android vendor tree |
| Codec2 V4L2 | Public source and Soong APEX/product fragment integrated | Full Android build requires a complete LineageOS 23 tree and allocator/vendor dependencies |
| Camera HAL | Runtime binaries found in restricted vendor-pack | Source and permitted redistribution not recovered |
| Audio HAL and four-amplifier routes | XML/runtime inputs found in restricted vendor-pack | Product source, init graph and firmware provenance still external |
| Gatekeeper/fingerprint | Runtime APEX/service and diagnostics found | Device-specific keymaster/Gatekeeper source and signing inputs restricted |
| SELinux/VINTF/init/gralloc/sensors | Runtime policy/config files found | No complete TB371FC product tree recovered |
| Clean clone Android build | Blocked | Missing complete device/vendor source tree and restricted inputs |
| Current preview images | Not publishable as current build | Existing images are historical UFS pack artifacts and are not relabeled |

This is a source-integration checkpoint. It does not claim a complete Android
product build or a newly generated flash package until the external product tree
and its permitted inputs are supplied.
