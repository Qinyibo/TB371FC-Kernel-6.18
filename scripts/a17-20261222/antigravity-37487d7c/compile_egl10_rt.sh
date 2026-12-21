#!/bin/sh
set -eu
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes
unshare -m sh -c '
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
cp <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes/egl10_render_test.c /var/tmp/gpu17-1221-fc-r5/egl10_render_test.c
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -c "
set -eu
/tmp/nd30/bin/clang --target=aarch64-linux-android36 --sysroot=/tmp/nd30/sysroot -O2 -Wall /tmp/egl10_render_test.c -lEGL -lGLESv3 -o /tmp/egl10_render_test
"
'
cp /var/tmp/gpu17-1221-fc-r5/egl10_render_test "$OUT/egl10_render_test"
rm -f /var/tmp/gpu17-1221-fc-r5/egl10_render_test /var/tmp/gpu17-1221-fc-r5/egl10_render_test.c
