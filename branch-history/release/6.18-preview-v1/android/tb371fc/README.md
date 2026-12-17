# TB371FC product fragment

This directory is the public product-side integration point for the preview tree.
It intentionally contains only build metadata and the public Codec2 V4L2 module.
Board-specific camera, audio, fingerprint, sensor, gralloc and vendor firmware
inputs are restricted external resources and are never copied into Git.

Add this directory to an Android 16/LineageOS 23 source tree, include it from the
device manifest, and select `tb371fc_lineage-userdebug`. The product pulls in
`com.android.hardware.media.c2.v4l2` through the normal Soong product graph.
