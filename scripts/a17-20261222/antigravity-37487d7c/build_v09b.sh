#!/bin/sh
set -eu
set -o pipefail
umask 022
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C SOURCE_DATE_EPOCH=1796963693

CHROOT=/var/tmp/role47-01a293b9/ubuntu
ROOT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6
V09_LIVE_APK=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09-overlay/live.apk
OUT_APK=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/v09b-overlay
OUT_DIR=$ROOT/vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l

# Remove invalid draft from first attempt
rm -rf "$OUT_DIR"/* "$OUT_APK"/* "$CHROOT/tmp/v09b"
mkdir -p "$OUT_APK" "$OUT_DIR" "$CHROOT/tmp/v09b/res/values" "$CHROOT/tmp/v09b/dummy/xml"
cp "$V09_LIVE_APK" "$CHROOT/tmp/v09b/live.apk"

cat > "$CHROOT/tmp/v09b/res/values/config.xml" <<'XML'
<resources>
    <bool name="config_enableUdcSysfsUsbStateUpdate">true</bool>
    <bool name="config_showNavigationBar">true</bool>
    <integer name="config_defaultPeakRefreshRate">144</integer>
    <integer name="config_defaultRefreshRate">144</integer>
</resources>
XML
echo '<device name="Android"/>' > "$CHROOT/tmp/v09b/dummy/xml/power_profile.xml"

cat > "$CHROOT/tmp/v09b/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.lenovo.tb371fc.framework.overlay"
    android:versionCode="37"
    android:versionName="DEV">
    <uses-sdk android:minSdkVersion="DEV" android:targetSdkVersion="DEV" />
    <application android:hasCode="false" />
    <overlay android:targetPackage="android" android:priority="10" android:isStatic="true" />
</manifest>
XML

chroot "$CHROOT" /bin/bash -c '
set -euo pipefail
JDK=/work/prebuilts/jdk/jdk21/linux-x86
JAVA=$JDK/bin/java
AAPT2=/work/out/host/linux-x86/bin/aapt2
ZIPALIGN=/work/out/host/linux-x86/bin/zipalign
APKSIGNER=/work/prebuilts/sdk/tools/linux/lib/apksigner.jar
KEY=/work/build/make/target/product/security/testkey.pk8
CERT=/work/build/make/target/product/security/testkey.x509.pem
D=/tmp/v09b
FW=/work/out/soong/.intermediates/frameworks/base/core/res/framework-res/android_common/package-res.apk

export LD_LIBRARY_PATH=/work/out/host/linux-x86/lib64
"$AAPT2" compile -v --dir "$D/res" -o "$D/values.zip"
"$AAPT2" compile -v --dir "$D/dummy" -o "$D/dummy_xml.zip"
"$AAPT2" link \
  --manifest "$D/AndroidManifest.xml" \
  -I "$FW" \
  -o "$D/tmp_link.apk" \
  "$D/values.zip" \
  "$D/dummy_xml.zip"

# Verify compiled resources before copying exact live AndroidManifest.xml + power_profile.xml
"$AAPT2" dump resources "$D/tmp_link.apk" > "$D/res-tmp.txt"
cat "$D/res-tmp.txt"

python3 - "$D/live.apk" "$D/tmp_link.apk" "$D/unsigned.apk" <<PY
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as zl, zipfile.ZipFile(sys.argv[2]) as zn, zipfile.ZipFile(sys.argv[3], "w") as zo:
    for name, ctype in [("AndroidManifest.xml", zipfile.ZIP_DEFLATED), ("res/xml/power_profile.xml", zipfile.ZIP_DEFLATED)]:
        zi = zipfile.ZipInfo(name, date_time=(2009, 1, 1, 0, 0, 0))
        zi.compress_type = ctype
        zo.writestr(zi, zl.read(name))
    zi = zipfile.ZipInfo("resources.arsc", date_time=(2009, 1, 1, 0, 0, 0))
    zi.compress_type = zipfile.ZIP_STORED
    zo.writestr(zi, zn.read("resources.arsc"))
PY

"$ZIPALIGN" -f -p 4 "$D/unsigned.apk" "$D/aligned.apk"
"$AAPT2" dump resources "$D/live.apk" > "$D/res-live.txt"
"$AAPT2" dump resources "$D/aligned.apk" > "$D/res-new.txt"
echo "=== V09B EXACT RESOURCE DIFF VS LIVE V08 ==="
diff -u "$D/res-live.txt" "$D/res-new.txt" || true

# Strict assertion: all 5 resources present, exact IDs and literal 144!
python3 - "$D/res-new.txt" <<PY
import sys
txt = open(sys.argv[1]).read()
for needle in [
    "resource 0x7f010000 bool/config_enableUdcSysfsUsbStateUpdate\n      () true",
    "resource 0x7f010001 bool/config_showNavigationBar\n      () true",
    "resource 0x7f020000 integer/config_defaultPeakRefreshRate\n      () 144",
    "resource 0x7f020001 integer/config_defaultRefreshRate\n      () 144",
    "resource 0x7f030000 xml/power_profile\n      () (file) res/xml/power_profile.xml type=XML",
]:
    assert needle in txt, f"MISSING: {needle!r}\nGOT:\n{txt}"
assert "entryCount=2" in txt and txt.count("resource 0x") == 5
assert "@" not in txt
print("V09B_EXACT_5_RESOURCES_LITERAL_144_OK")
PY

export LD_LIBRARY_PATH="$JDK/lib:$JDK/lib/jli"
"$JAVA" -jar "$APKSIGNER" sign \
  --key "$KEY" --cert "$CERT" \
  --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --out "$D/TB371FCFramework.apk" "$D/aligned.apk"
"$JAVA" -jar "$APKSIGNER" verify --verbose --print-certs "$D/TB371FCFramework.apk" | grep -E "Verifies|Verified using|SHA-256 digest:"

export LD_LIBRARY_PATH=/work/out/host/linux-x86/lib64
"$ZIPALIGN" -c -v 4 "$D/TB371FCFramework.apk"
"$AAPT2" dump badging "$D/TB371FCFramework.apk" | head -n 8
'
cp "$CHROOT/tmp/v09b/TB371FCFramework.apk" "$OUT_APK/TB371FCFramework.apk"
rm -rf "$CHROOT/tmp/v09b"
sha256sum "$OUT_APK/TB371FCFramework.apk"
