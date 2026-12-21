#!/bin/sh
set -eu
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
export U L S
mkdir -p "$L/tmp/s_in"
unshare -m --net --propagation private /bin/sh -eu -c '
    mount --bind "$L" "$L"
    mount --bind "$S" "$L/tmp/s_in"
    mount -t proc -o nosuid,nodev,noexec proc "$L/proc"
    cat > "$L/tmp/in_apk.sh" <<'\''INNER'\''
#!/bin/bash
set -eu
W=/work
S=/tmp/s_in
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
echo "=== JamesDSP APK BADGING ==="
"$AAPT2" dump badging "$S/jdsp-src/LightningDSP/release-artifacts/JamesDSP-v1.6.15-56-root-full-universal-release-signed.apk" 2>&1 | head -n 45
TMP=/tmp/hdr10p_sf_apk_build
rm -rf "$TMP"
mkdir -p "$TMP/cls" "$TMP/assets" "$TMP/dex"
"$JAVAC" -Xlint:-deprecation -cp "$AJAR" -d "$TMP/cls" \
    "$APP/src/org/example/hdr10ptest/Hdr10pActivity.java" \
    "$APP/src/org/example/hdr10ptest/Hdr10pInstr.java"
"$JAVA" -cp "$W/prebuilts/sdk/tools/linux/lib/d8.jar" com.android.tools.r8.D8 --min-api 35 --lib "$AJAR" --output "$TMP/dex" "$TMP/cls/org/example/hdr10ptest/"*.class
for f in stripped sceneA_only sceneB_only dynamic; do
    cp "$S/hdr10p_test_v2/hdr10p_v2_${f}.hevc" "$TMP/assets/hdr10p_v2_${f}.hevc"
done
"$AAPT2" link -o "$TMP/unsigned.apk" -I "$AJAR" --manifest "$APP/AndroidManifest.xml" -A "$TMP/assets" -0 hevc
python3 - "$TMP/unsigned.apk" "$TMP/dex/classes.dex" "$TMP/withdex.apk" <<'\''PY'\''
import sys, zipfile
src, dex, dst = sys.argv[1:4]
with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w") as zout:
    for info in zin.infolist():
        zout.writestr(info, zin.read(info.filename))
    zi = zipfile.ZipInfo("classes.dex")
    zi.compress_type = zipfile.ZIP_STORED
    zout.writestr(zi, open(dex, "rb").read())
PY
LD_LIBRARY_PATH="$JDK/lib:$JDK/lib/jli" "$JAVA" -jar "$APKSIGNER" sign --key "$KEY" --cert "$CERT" --out "$S/hdr10p-sf-test.apk" "$TMP/withdex.apk"
LD_LIBRARY_PATH="$JDK/lib:$JDK/lib/jli" "$JAVA" -jar "$APKSIGNER" verify --print-certs "$S/hdr10p-sf-test.apk"
ls -la "$S/hdr10p-sf-test.apk"
sha256sum "$S/hdr10p-sf-test.apk"
rm -rf "$TMP"
echo HDR10P_SF_APK_BUILT
INNER
    chroot --userspec=1000:1000 "$L" /bin/bash /tmp/in_apk.sh
    rm -f "$L/tmp/in_apk.sh"
'
