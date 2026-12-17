# Four-speaker rotation on TB371FC

Apply 0004 with git apply --unidiff-zero after 0003 in hardware/interfaces.
The product enables ro.audio.monitorRotation. The primary AIDL module
publishes a layout on screen rotation. The PCM writer takes one snapshot
per chunk of up to 480 frames. This changes the onboard TDM path only.

Build rotation_test.cpp with g++ -std=c++17 -O2 -Wall -Wextra -Werror
and -I pointing to hardware/interfaces/audio/aidl/default. Run the binary.
On 2026-12-12 all four rows passed at 0, 1, 117, 479 and 480 frames
including unaligned input and a trailing output sentinel.

With the camera above the display at 90 degrees, a listener identified
isolated slots 0/1/2/3 as TL/TR/BL/BR. On the combined 0004+0005 device
build, Android reported these layouts to the primary HAL (monotonic log).

    122.483  AHAL_Module: TB371FC speaker rotation DEG_90 slots LRLR
    122.972  AHAL_Module: TB371FC speaker rotation DEG_180 slots LLRR
    123.481  AHAL_Module: TB371FC speaker rotation DEG_270 slots RLRL
    123.948  AHAL_Module: TB371FC speaker rotation DEG_0 slots RRLL

Display orientation matched each row. Automatic rotation and the saved
rotation value were restored. Listening in all four postures remains open.
