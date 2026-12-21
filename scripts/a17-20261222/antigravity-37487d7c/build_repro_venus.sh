#!/bin/sh
set -eu
L=/var/tmp/role47-01a293b9/ubuntu
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes
unshare -m sh -c '
set -eu
mount --bind /var/tmp/gpu17-1221-fc-r5 /var/tmp/role47-01a293b9/ubuntu/tmp
cp <HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes/repro_venus_flush.c /var/tmp/gpu17-1221-fc-r5/repro_venus_flush.c
chroot /var/tmp/role47-01a293b9/ubuntu /bin/sh -c "
set -eu
/tmp/nd30/bin/clang --target=aarch64-linux-android36 --sysroot=/tmp/nd30/sysroot -O2 -Wall /tmp/repro_venus_flush.c -o /tmp/repro_venus_flush
ls -la /tmp/repro_venus_flush
"
'
cp /var/tmp/gpu17-1221-fc-r5/repro_venus_flush "$OUT/repro_venus_flush"
rm -f /var/tmp/gpu17-1221-fc-r5/repro_venus_flush /var/tmp/gpu17-1221-fc-r5/repro_venus_flush.c
echo BUILT_REPRO_VENUS_FLUSH
