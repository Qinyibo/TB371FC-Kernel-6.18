# TB371FC R2: built-in ADSP firmware diagnostic

2026-12-05. **Host-side verified; not booted or flashed.** This is a local diagnostic alternative to the early PAS variant, not a release image.

## What changed

Earlier on-device PAS runs reached the firmware loader but returned `-ENOENT` for `adsp.mdt`. Stock MDT fragments need file lookups too. The enabled SM8250 ADSP DT node has no firmware-name override; the driver requests `adsp.mdt` by default. In the pinned ACK firmware loader, the built-in table is checked before filesystem lookup and also serves the preallocated buffers used for split MDT segments. This variant separates firmware availability from the timing of the first-stage Android handoff. It does not establish PAS authentication, ADSP running state, APR availability, or speaker output.

Exactly seven existing GPU/touch firmware records were retained and 20 ADSP records added. Source configuration changes are limited to `CONFIG_EXTRA_FIRMWARE` and `CONFIG_EXTRA_FIRMWARE_DIR`. Compile/link completed in an isolated overlay over exact R2 inputs. Kernel release and the full linked kernel export CRC set compare equal. The original early-PAS ramdisk and embedded DTB are byte-identical; only the kernel blob, header length and boot-ID digest changed. The new ARM64 Image header span is 65,732,608 bytes, versus 50,266,112; fitting the packed boot partition does not establish ABL bootability or memory placement.

## Offline evidence

- The ELF firmware table verifier followed all 27 address records into the ARM64 Image and compared each exact byte sequence with the locally sourced payload. The original seven entries were also tested separately as a positive control against the original Image.
- The stock MDT contains 18 loadable segments; all 17 needed split-buffer reads have exact matching file sizes. Hash metadata is in the MDT, and the relocatable load range spans 30,408,704 bytes.
- Packed 96 MiB boot SHA-256: `66c2fb32acf444a898bf34325ca161ea30bf572ca1583e4989de7a5cc502ec43`.
- Uncompressed kernel: `beabf0eb74ab68172c793c22729aff8510ce9c4665aa7d6b5e613c05e7f4d01c`; gzip: `c042d4412687ce6e950245b975a292e832e31c8a4da3167fc962eb9bee91e464`.
- Ramdisk: `08b95482042fa43423009dab1890aed89583540f46113249e48e06ed669fa79c`; embedded DTB: `6059e673695d491380836d1ebe5fb269803202928436f6059021e1e02f811678`.

Reproduce the table check with `python3 -B verify_builtin_fw_table.py --nm llvm-nm <Image> <vmlinux> <local-firmware-dir> <original-name-list> <adsp-name-list>`. Each input list is one exact firmware name per line. Firmware files and boot images are not distributed here.

## First hardware gate

Establish independently demonstrated recovery, power and USB access before any candidate boot. Keep the installed R2 session intact until then. Compare against the smaller, kernel-identical early PAS candidate if safe; do not conflate bootloader placement with DSP startup. For the built-in variant capture absence/presence of firmware failure, PAS SCM authentication/reset result, remoteproc state and APR events, with USB boot recovery checked. Do not enable real amplifiers before the staged audio gates.
