#!/bin/sh
set -eu
L=/var/tmp/role47-01a293b9/ubuntu
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
mkdir -p "$L/tmp/hevcprobe"
cp "$S/HevcEncProbe.java" "$L/tmp/hevcprobe/HevcEncProbe.java"
chroot "$L" /bin/bash -c '
set -euo pipefail
JDK=/work/prebuilts/jdk/jdk21/linux-x86
JAVAC=$JDK/bin/javac
JAVA=$JDK/bin/java
AJAR=$(find /work/prebuilts/sdk /work/out/soong/.intermediates/frameworks/base/framework -name 'android.jar' -o -name 'framework.jar' 2>/dev/null | grep -E 'public/android.jar|javac/framework.jar' | sort | tail -n 1)
D8JAR=$(find /work/prebuilts/r8 /work/out/host /work/prebuilts/sdk -name 'd8.jar' -o -name 'r8.jar' 2>/dev/null | sort | head -n 1)
echo "AJAR=$AJAR D8JAR=$D8JAR"
cd /tmp/hevcprobe
"$JAVAC" --release 11 -cp "$AJAR" HevcEncProbe.java
export LD_LIBRARY_PATH="$JDK/lib:$JDK/lib/jli"
"$JAVA" -cp "$D8JAR" com.android.tools.r8.D8 --min-api 35 --output . HevcEncProbe.class HevcEncProbe\$EncOut.class
ls -la classes.dex
'
cp "$L/tmp/hevcprobe/classes.dex" "$S/hevcenc_probe.dex"
rm -rf "$L/tmp/hevcprobe"
ls -la "$S/hevcenc_probe.dex"
