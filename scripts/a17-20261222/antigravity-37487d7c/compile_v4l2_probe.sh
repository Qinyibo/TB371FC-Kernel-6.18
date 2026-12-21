#!/bin/sh
set -eu
L=/var/tmp/role47-01a293b9/ubuntu
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes
mkdir -p "$OUT"
cp "$OUT/v4l2_probe.c" "$L/tmp/v4l2_probe.c"
chmod 644 "$L/tmp/v4l2_probe.c"
# Compile with NDK r30 from /var/tmp/gpu17-1221-fc-r5/nd30 inside unshare bind-mount!
unshare -m sh -c '
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
cp <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes/v4l2_probe.c /var/tmp/gpu17-1221-fc-r5/v4l2_probe.c
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -c "
set -eu
/tmp/nd30/bin/clang --target=aarch64-linux-android36 --sysroot=/tmp/nd30/sysroot -O2 -Wall /tmp/v4l2_probe.c -o /tmp/v4l2_probe
ls -la /tmp/v4l2_probe
"
'
cp /var/tmp/gpu17-1221-fc-r5/v4l2_probe "$OUT/v4l2_probe"
rm -f /var/tmp/gpu17-1221-fc-r5/v4l2_probe /var/tmp/gpu17-1221-fc-r5/v4l2_probe.c "$L/tmp/v4l2_probe.c"
file "$OUT/v4l2_probe" 2>/dev/null || ls -la "$OUT/v4l2_probe"
