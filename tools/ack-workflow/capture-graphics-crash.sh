#!/system/bin/sh
# Keep early graphics diagnostics on CDC when this boot has no USB ADB.
/system/bin/timeout 600 /system/bin/logcat -b main -b system -b crash -v brief -T 1 \
    SurfaceFlinger:V RenderEngine:V drmhwc:V GraphicBufferAllocator:V DEBUG:V \
    libc:F AndroidRuntime:E '*:S' |
while IFS= read -r event; do
    printf '<3>TB371FC_NATIVE_ANDROID_CRASH %s\n' "$event" > /dev/kmsg
done
