#!/bin/sh
set -u
ps -o pid,stat,time,comm
echo "---"
ls -lh /var/tmp/role47-01a293b9/ubuntu/work/out/soong/.intermediates/hardware/interfaces/audio/aidl/default/jamesdsp/libjamesdspaidl/ 2>&1 || true
echo "---"
cat /var/tmp/v16-jdsp-37487d7c/build.log
