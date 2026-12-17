# History and workspace coverage audit

The audit was performed against the release branch and all currently available
remote branches on 2026-12-11. Historical branches were preserved and no remote
history was rewritten.

| Source | Commit reviewed | Disposition |
| --- | --- | --- |
| `origin/exp/native-display-6.18` | `9ae8564d2` | Display, panel, backlight and firmware provenance retained in kernel and resource records |
| `origin/collab/camera-reproduction-20261206` | `ef97d2f89` | Camera sensor driver and reproduction evidence retained |
| `origin/collab/integrate-618-batch1` | `c489a69b5` | Duplicate board enable block excluded after consolidation |
| `origin/collab/integrate-618-batch2` | `bff9ec2d6` | TFA/QS, USB audio and pack integration retained |
| `origin/collab/integrate-618-batch3` | `b8ad652cc` | QSEECOM compatibility and module evidence retained |
| `origin/collab/integrated-qs` | `46845ab51` | QS TDM diagnostic retained as evidence and optional packaging input |
| `origin/collab/ufs-native-281` | `c6b4d86c8` | UFS and four-speaker validation retained |
| `origin/collab/aosp17-qpr2-offline-prep` | `c084dc7f0` | Android 17 notes retained as future consumer guidance |
| original `/hy-tmp/ack-61865-planA` | audited 2026-12-11 | Source, pack and restricted-resource paths recorded without deletion |

The release branch now contains the public kernel source, DTS/DTSI, defconfig,
module build entry, DTB/DTBO build entry, vendor audit manifest and the
parameterized bottom-layer pack entry. The following remain external by design
when redistribution is restricted: proprietary HAL binaries, vendor images,
DSP/WLAN/camera firmware, signing material and historical build caches.

The uncommitted files visible in the release worktree at audit time were not
silently discarded. They remain outside the release commits pending separate
source review. In particular, the netfilter/TFA edits and the hall-lid file were
not treated as release content without a provenance and kernel/userspace-boundary
review.
