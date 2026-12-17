# TB371FC stock four-codec TDM slot audit

Both firmware blobs were read from the read-only vendor backup, matched the container's declared size (26245) and CRC32, and were decoded against the packed TFA9894 descriptors. QS SHA256 `a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81`; YC SHA256 `8e7d4a1c4d9587382150cd949e202100d64e17447719a6b6efdb7611ffb952f5`. The names and fields below match across both files; this does not imply matching amp calibration or authorize interchanging the containers.

| I2C | Container device | TDMSPKS (sink 0) | TDMDCS (sink 1) | TDMCF2S (source 3) |
| --- | --- | --- | --- | --- |
| 0x34 | pri_l | 0 | 1 | 0 |
| 0x37 | pri_r | 0 | 1 | 1 |
| 0x36 | sec_l | 2 | 3 | 2 |
| 0x35 | sec_r | 2 | 3 | 3 |

All devices encode TDMSLOTS=3, TDMSLLN=31, TDMSSIZE=31 in their defaults (four slots and 32 bits per sample/slot under the N-minus-one fields). Voice-specific profile entries override the secondary pair's sink mapping to 0/1, so voice is not a reliable reference for default media routing. `TDMCF2S` is a transmit/source slot and must not be mistaken for one playback lane per physical speaker. The codec driver's `set_tdm_slot` is a no-op in the staged driver, so the container configuration matters. Pair mapping is now supported without concluding the individual DSP input selection or the absolute physical upper/lower placement. For first listening, use a protected one-device-at-a-time test, not only a one-lane stimulus through a pair.

The separate dummy backend patch leaves the ASM frontend format unchanged, explicitly opts in to ADM/AFE S32, and requires all four amp nodes unavailable. The previously verified diagnostic already sets four 32-bit physical slots; its sample format was S16, not a 16-bit wire-slot width. The upstream routing code handles S16/S24 directly and lacks an S32 format case (https://github.com/torvalds/linux/blob/v6.18/sound/soc/qcom/qdsp6/q6routing.c). AFE supplies sample width separately from the TDM slot width (https://github.com/torvalds/linux/blob/v6.18/sound/soc/qcom/qdsp6/q6afe-dai.c). Compiled changed objects with the project's pinned Clang; actual firmware acceptance and physical playback are not claimed.

QS/YC remains open. The 4.19 image found under the stock-first-init working name was positively identified as modified local r108 #53, not Lenovo #50. Its IKCONFIG must not be passed off as evidence from the exact production build. No matching successful strap log was found in the checked Windows log archives. The current tablet and its digital loop were left unchanged.
