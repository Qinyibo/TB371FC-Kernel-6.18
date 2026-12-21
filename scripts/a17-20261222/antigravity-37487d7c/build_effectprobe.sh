#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
rm -rf /tmp/ep && mkdir -p /tmp/ep
"$W/prebuilts/jdk/jdk21/linux-x86/bin/javac" -cp "$W/prebuilts/sdk/36/public/android.jar" -d /tmp/ep "$S/EffectProbe.java"
JAVA_HOME="$W/prebuilts/jdk/jdk21/linux-x86" PATH="$W/prebuilts/jdk/jdk21/linux-x86/bin:$PATH" "$W/prebuilts/sdk/tools/linux/bin/d8" --output "$S" /tmp/ep/EffectProbe.class
mv -f "$S/classes.dex" "$S/effectprobe.dex"
ls -la "$S/effectprobe.dex"
