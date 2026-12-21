#!/bin/sh
set -eu
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes
unshare -m sh -c '
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
cp <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes/egl_configs_probe.c /var/tmp/gpu17-1221-fc-r5/egl_configs_probe.c
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -c "
set -eu
/tmp/nd30/bin/clang --target=aarch64-linux-android36 --sysroot=/tmp/nd30/sysroot -O2 -Wall /tmp/egl_configs_probe.c -lEGL -o /tmp/egl_configs_probe
"
'
cp /var/tmp/gpu17-1221-fc-r5/egl_configs_probe "$OUT/egl_configs_probe"
rm -f /var/tmp/gpu17-1221-fc-r5/egl_configs_probe /var/tmp/gpu17-1221-fc-r5/egl_configs_probe.c
ls -la "$OUT/egl_configs_probe"
