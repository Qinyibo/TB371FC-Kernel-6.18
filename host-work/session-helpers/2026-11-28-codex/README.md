# 2026-11-28 Codex session host helpers

Host-side scripts used during the 2026-11-28 Tianma dual-DSI, Adreno 650, and QCA6390 session. They are kept here, rather than under `scripts/`, because they are session orchestration wrappers with machine-local paths.

Official in-tree build, pack, and CDC tools remain under `scripts/`.

`android16-source-audit/` holds Apache-2.0 AOSP excerpts inspected while listing Android 16 ADB inputs. Firmware blobs and recovery images from this session were left out of the repository.

`los23-local/` holds the 2026-11-28 Android 16 / LineageOS 23 host helpers. Preferred environment variables are `TB371FC_SESSION_ROOT`, `TB371FC_ROLLBACK`, `TB371FC_ANDROID_TRANSPORT`, and `TB371FC_KEEP_EARLY_WATCHDOG`. The complete Windows host-tool changes also live on `collab/twrp-pstore-readback` under `scripts/los23/host/`; `windows-cdc-host.patch` is the same diff for this session tree.
