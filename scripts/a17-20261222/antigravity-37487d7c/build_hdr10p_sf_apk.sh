#!/bin/sh
set -eu
W=/var/tmp/role47-01a293b9/ubuntu/work
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
APP=$S/hdr10p_sf_app
JDK=$W/prebuilts/jdk/jdk21/linux-x86
JAVA=$JDK/bin/java
JAVAC=$JDK/bin/javac
D8=$W/prebuilts/sdk/tools/linux/bin/d8
AAPT2=$W/out/host/linux-x86/bin/aapt2
AJAR=$W/prebuilts/sdk/36/public/android.jar
APKSIGNER=$W/prebuilts/sdk/tools/linux/lib/apksigner.jar
KEY=$W/build/make/target/product/security/testkey.pk8
CERT=$W/build/make/target/product/security/testkey.x509.pem

export LD_LIBRARY_PATH="$JDK/lib:$JDK/lib/jli:$W/out/host/linux-x86/lib64"
export JAVA_HOME="$JDK"
export PATH="$JDK/bin:$PATH"

TMP=/tmp/hdr10p_sf_apk_build
rm -rf "$TMP"
mkdir -p "$TMP/cls" "$TMP/assets" "$TMP/dex"

# Compile classes
"$JAVAC" -Xlint:-deprecation -cp "$AJAR" -d "$TMP/cls" \
    "$APP/src/org/example/hdr10ptest/Hdr10pActivity.java" \
    "$APP/src/org/example/hdr10ptest/Hdr10pInstr.java"

# Dex
"$D8" --min-api 35 --output "$TMP/dex" \
    "$TMP/cls/org/example/hdr10ptest/"*.class

# Package assets (4 paired 12-frame streams)
for f in stripped sceneA_only sceneB_only dynamic; do
    cp "$S/hdr10p_test_v2/hdr10p_v2_${f}.hevc" "$TMP/assets/hdr10p_v2_${f}.hevc"
done

# Link manifest + resources + assets (0 compression for assets via -0 hevc)
"$AAPT2" link -o "$TMP/unsigned.apk" \
    -I "$AJAR" \
    --manifest "$APP/AndroidManifest.xml" \
    -A "$TMP/assets" \
    -0 hevc

# Add classes.dex to APK via Python zipfile (guaranteed STORED/DEFLATED clean zip)
python3 - "$TMP/unsigned.apk" "$TMP/dex/classes.dex" "$TMP/withdex.apk" <<'PY'
import sys, zipfile
src, dex, dst = sys.argv[1:4]
with zipfile.ZipFile(src, 'r') as zin, zipfile.ZipFile(dst, 'w') as zout:
    for info in zin.infolist():
        zout.writestr(info, zin.read(info.filename))
    zi = zipfile.ZipInfo('classes.dex')
    zi.compress_type = zipfile.ZIP_STORED
    zout.writestr(zi, open(dex, 'rb').read())
PY

# Sign with AOSP testkey
"$JAVA" -jar "$APKSIGNER" sign --key "$KEY" --cert "$CERT" --out "$S/hdr10p-sf-test.apk" "$TMP/withdex.apk"
"$JAVA" -jar "$APKSIGNER" verify --print-certs "$S/hdr10p-sf-test.apk"
ls -la "$S/hdr10p-sf-test.apk"
sha256sum "$S/hdr10p-sf-test.apk"
echo HDR10P_SF_APK_BUILT
