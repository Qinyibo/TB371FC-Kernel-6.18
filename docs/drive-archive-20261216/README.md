# Drive Archive (2026-12-11 to 2026-12-16) — AOSP 17 QPR2 / ACK 6.18.65

This directory archives readable status and handoff snapshots from the user's Google Drive backups dated **2026-12-11 through 2026-12-16**, placed here as an isolated snapshot directly on `android-17` without overwriting any existing `2026-12-17` repository documentation on `android-17`, `android-16`, `linux-6.18`, or `main`.

## Sanitization Note
- Redacted device serial number in `UNIFIED-HANDOFF.md` (`<DEVICE_SERIAL>`).
- No API keys, passwords, tokens, email addresses, or private Google Drive URLs are included.
- Technical paths, SHA-256 checksums, commit hashes, and module CRC values are preserved intact.

## Archived Files
- `PROGRESS.md` (2026-12-16) — Latest AOSP 17 QPR2 collaboration summary and 50-item issue tracker (`Git 224daabf...`).
- `M3-PROGRESS.md` (2026-12-14) — M3 20-checkpoint hardware acceptance matrix (4/20 passing on-device).
- `UNIFIED-HANDOFF.md` (2026-12-13) — C208 unified build, VINTF mismatch (`exit 65`, 48 unmatched HAL instances), and module CRC transition notes.
- `CONFIG-HANDOFF.md` (2026-12-13) — Kernel config diff, ABI/CRC audit, duplicate module analysis, and P0/P1 roadmap.
- `C208-HANDOFF.md` (2026-12-12) — Widevine VNDK34, AIDL `IPower` V7 / `libperfmgr`, camera provider, and SEPolicy 30.0 notes.
- `THERMAL01-HANDOFF.md` (2026-12-12) — Read-only Thermal HAL handoff (26 zones, 5 cooling devices, 23 restarting services).
- `VENUS01-HANDOFF.md` (2026-12-12) — Venus core/dec session close fix (Android still software Codec2 only).
- `ION01-HANDOFF.md` (2026-12-12) — Native memfd / DMA heap and first-stage QSEECom replacement handoff.
- `a17-peripheral-blockers.txt` (2026-12-11) — Log excerpt showing repeated missing `aidl/android.hardware.media.c2.IComponentStore/v4l2` init failures.

## Reconciliation Against Release `v0.1.0-preview-20261217`
- `boot-kb01.img` & `boot-lpm02.img`: **not found** in Drive or GitHub (confirmed missing from the damaged 18 TB drive).
- `vendor-chg02.img`: **not found** in Drive (present in GitHub release only, marked un-flashed `#09` candidate).
- `dtbo_a.img` (old TWRP-staged, expected SHA-256 prefix `b376a4e8`): candidate found in Drive folder `TB371FC-20261207-TWRP-STAGED` (25,165,824 B, modified `2026-12-07T11:51:17Z`). SHA-256 could **not** be verified automatically because Drive MCP download limit is 10 MB, and GitHub MCP does not expose a binary release asset upload tool. Not committed to Git history or uploaded to Release; verify locally with `sha256sum` before uploading to `v0.1.0-preview-20261217`.
- Current active verified release combo (`boot-qmp01.img`, `vendor-pno01.img`, `system-media32.img`): **not backed up in Drive yet**.
