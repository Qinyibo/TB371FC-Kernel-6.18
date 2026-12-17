#!/usr/bin/env bash
# New staging tree only. The A17 software C2 store is provided by the system.
set -euo pipefail
cd "$1"
test "$(basename "$PWD")" = vendor
test -f etc/init/init.tb371fc.video.rc
test -f etc/vintf/manifest/android.hardware.media.c2-v4l2.xml
test -d tb371fc-c2-v4l2
grep -q 'service vendor.tb371fc_c2_v4l2 /data/misc/tb371fc-c2-v4l2-service' etc/init/init.tb371fc.video.rc
grep -q 'IComponentStore/v4l2' etc/vintf/manifest/android.hardware.media.c2-v4l2.xml
rm etc/init/init.tb371fc.video.rc etc/vintf/manifest/android.hardware.media.c2-v4l2.xml
rm -r tb371fc-c2-v4l2
rm bin/hw/android.hardware.media.omx@1.0-service bin/hw/vendor.qti.media.c2@1.0-service
