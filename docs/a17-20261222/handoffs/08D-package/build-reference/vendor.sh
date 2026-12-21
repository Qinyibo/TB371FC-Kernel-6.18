#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/w08
D=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/$1
export W D
if [ "$#" = 1 ];then
    mkdir "$D"
    modprobe erofs
    exec unshare -m --net --propagation private /bin/sh "$0" "$1" private
fi
python3 -B -u "$W/vendor.py" 2>&1 | tee "$D/build.log"
