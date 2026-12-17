# TB371FC HI1339 front-camera base color calibration

## Scope

Single-light baseline for camera ID 1, Hynix HI1339, using the user's actual
front-camera RAW captures. This only changes the front software ISP. Camera 0
S5K4H7 processing, microphone, audio, storage, kernel and boot partitions are
not changed. Runs on the existing dual-camera bring-up; the HAL bind mount is
temporary and is not part of the persistent boot image.

## Evidence and limits

- Capture: 4208 x 3120 native packed MIPI RAW10, 5264 bytes per row; each capture
  validated three consecutive frames before saving the last to temporary storage.
  Bayer GBRG, black level 64, saturation code 1023.
- `measurements.json` preserves all 24 chart patches, six unprinted neutral
  regions on the reverse Siemens-star card, Bayer-site means and standard
  deviations, sample counts, clipping, sample centers, and source-frame hashes.
  The reverse target is used for neutral balance, not assumed to be a certified
  18% reflectance card. Full images, JPGs, and audio/video are not repository
  artifacts. Keep people's pixels and voices out of Git.
- Neutral front RAW gains relative to green: red **2.1064**, blue **1.8154**.
  The ISP starts with these gains and allows limited scene adaptation. Gray is
  kept gray in the chroma pass. Quantized Q5 deltas in the luma-preserving
  display-domain transform are **[34, -13, 26, 74]**.
- `python fit_check.py` reproduces the white-balance anchors, quantized profile
  and fitted-model metrics using only the committed aggregate measurements.
  Eighteen-color leave-one-patch-out normalized chroma RMSE is 0.4310, versus
  0.4823 with the previous matrix in the same model (about 11% lower).
  This is not a measured post-update Delta E or a multi-illuminant certification.
  The card model/edition was not verified; the nominal Classic values are an
  approximate reference. [X-Rite documents edition-dependent differences](https://www.xrite.com/en/service-support/new_color_specifications_for_colorchecker_sg_and_classic_charts).
- Pre-change chart recording: actual Aperture JPEG 1920x1440; captured AVC
  clip decoded in Windows WPF at 720x1266, video track 2.399 s, 17 frames
  with AAC track. This proves the old native clip is playable, not that the
  baseline raises frame rates. The new front path is still a software ISP.

## Build and deployment

Run `ANDROID_CXX=/path/to/aarch64-linux-android34-clang++ ABI_ROOT=/path/to/abi bash build.sh`.
Requires the GPL-2.0 Elish reference source at commit
`4197f3f5f66ba486a5c8b65913c65fd582dddd01`
([upstream](https://github.com/Lw5959/xiaomi-elish-linux-6.18)),
the existing Android 16 Camera HAL ABI headers and the target VNDK libraries.
Keep `-z global`: this build otherwise loses the existing buffer import.
Exact tested HAL SHA-256 is
`fa9daadd41299654aba084342326da79be7fc3b1500972add5c9beabc24af4d3`.
Source used by the build: `2f8d4d876d9e2b6f680251ade47a66b2347c5aa586d0ef9ea67b23cb742999bf`.

The diagnostic capture helper accesses only the front route
HI1339 -> CSIPHY1 -> CSID1 -> VFE1, excludes the rear and saves exactly one frame
only when explicitly run with the chart positioned. Close camera clients first;
delete its tmpfs output and any scratch copies after extracting chart statistics.
The `camera2-smoke` app keeps JPEG and encoded video in memory and writes
only counters. It is disposable and should be uninstalled after testing.
