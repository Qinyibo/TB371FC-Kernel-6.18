# A17 CPU statistics on the 2026-12-07 TB371FC ACK tree

The platform service requires the pinned CPU stats ring buffers. Its BPF
programs use tp_btf for sched_switch, cpu_frequency and sched_process_free.
The previous kernel omitted vmlinux BTF. Android's bpf.progs_loaded=1 alone
does not establish per-program success.

## Inputs and build

Use the prepared c22205f6c5bc5c483d45ffd8d39340a505976a2a-based board
sources, original 6.18.65 output and Clang r596125 bin directory. This is
a reproducible delta for the pinned local inputs, not the full M6 source
release. Apply remove-dsi-delay.patch once to the source snapshot with
patch -p1 --fuzz=0 on dsi.c with SHA-256
2f4f20d8f8066f7bb168c0ad6ae1635e89387aee2023c17f6bd4c98a1a40d6c9.
It removes the disabled board-only delayed reprobe
and its unchecked device_attach. The active command line never enabled it.

Obtain these Ubuntu jammy amd64 packages from the signed archive. Do not
install them globally. The script verifies both SHA-256 digests.

- pool/universe/d/dwarves/pahole_1.22-8_amd64.deb
- pool/main/libb/libbpf/libbpf0_0.5.0-1_amd64.deb

Use pahole 1.22 for the existing vendor ABI. Version 1.25 enabled Clang
btf_type_tag annotations seen by genksyms and changed module_layout.
The 1.22 build keeps all 489 module_layout type definitions identical to
the deployed build. No modversion, symbol version or loading checks change.
Use host libbpf.so.1 for the BTF parser, kmod for CRC checks, and AOSP host
mkbootimg and unpack_bootimg. Both the baseline and final .config are SHA-pinned. This build now
includes ../perfetto/perfetto.config after the BTF configuration. For
the BTF-only historical result below, use build-native.sh at 24c87f97c.

```sh
bash build-native.sh "$SRC" "$BASE_OUT" "$DEBS" "$LLVM_BIN" "$WORK"
export PATH="$LLVM_BIN:$PATH"
python3 check-module-set.py "$BASE_OUT" "$WORK/out" "$RAMDISK" "$VENDOR" "$UPPER"
bash repack-kernel.sh "$EARLY_UFS_BOOT" "$WORK/out/arch/arm64/boot/Image.gz" \
  affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9 "$WORK/pack"
```

Supply the actual unpacked module trees. Only built-in exports and the
packaged modules may satisfy imports. The physical vendor also has 44
incompatible 4.19 remnants. They are counted separately and must be
removed with their legacy load entries in M2. The five pre-existing
modpost warnings include four unversioned built-ins and one cfg80211
import. None of the 8,549 checked module version entries had a zero or
mismatched CRC. This check covers versioned imports, not every runtime
dependency. Validate binding on device too.

## M1 native122 evidence

- Boot v2, 64,122,880 bytes, SHA-256 a8d4f0328b0c3e3361035fefc44d6d9b81de6ad95ab7de281d7ffd5eec96a66e.
- Thermal01 vendor unchanged 95fe73ba0b760c0c28838802835d71960699fd67dc3c49e2e083d021c3e28ab7.
- Image.gz 4e947b2a9d1a69a54fb9d9d52d8188f0f601e309aed35b817c923e21c9a2001e.
- Original DTB and ramdisk byte-identical. Vendor and upper have 3,214
  and 225 entries respectively with zero unlabeled.
- 16,179 prior exports preserved, five added. 147 packaged 6.18.65
  modules matched. Exact boot readback and runtime config matched.
- Bootloader reboot to ADB 25.968 s. Early mount 6 ms. Boot completed,
  user 0 RUNNING_UNLOCKED, bootctl successful slot 0, 41 sensors,
  Wi-Fi IPv4, Bluetooth ON, USB UFP and Thermal HAL Ready. The host's
  first query ran before unlock. These results were collected later in
  the same boot. This was not a power-off test.
- See cpu-progress.txt and the device migration README for the test.
  BPF errors for fuseMedia and dmabufStats remain separate. The kernel
  still lacks FUSE_BPF and KPROBES. Perfetto is a separate change.
