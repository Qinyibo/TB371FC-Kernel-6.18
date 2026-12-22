#!/bin/sh
set -eu
umask 022
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
SC=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
mkdir -p "$L/tmp/rro22/res/values" "$L/tmp/rro22/res/xml"

# Copy exact pulled framework-res.apk & old v21 APK & source power_profile.xml
cp "$SC/framework-res-s04.apk" "$L/tmp/rro22/framework-res.apk"
cp "$SC/TB371FCFramework_v21.apk" "$L/tmp/rro22/fw_v21.apk"
cp "$L/work/device/lenovo/tb371fc/rro/TB371FCFramework/res/xml/power_profile.xml" "$L/tmp/rro22/res/xml/power_profile.xml"

cat > "$L/tmp/rro22/AndroidManifest.xml" << 'EOF'
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.lenovo.tb371fc.framework.overlay"
    android:versionCode="37"
    android:versionName="DEV">
    <uses-sdk android:minSdkVersion="DEV" android:targetSdkVersion="DEV" />
    <application android:hasCode="false" />
    <overlay android:targetPackage="android"
        android:isStatic="true" android:priority="10" />
</manifest>
EOF

cat > "$L/tmp/rro22/res/values/config.xml" << 'EOF'
<resources>
    <bool name="config_enableUdcSysfsUsbStateUpdate">true</bool>
    <bool name="config_showNavigationBar">true</bool>
    <bool name="config_enableAppLaunchBlur">false</bool>
    <integer name="config_defaultPeakRefreshRate">144</integer>
    <integer name="config_defaultRefreshRate">144</integer>
</resources>
EOF

chmod -R a+rX "$L/tmp/rro22"
chmod 777 "$L/tmp/rro22"

cat > /tmp/inside_rro22.sh << 'INNER'
#!/bin/sh
set -eu
umask 022
A=/work/out/host/linux-x86/bin/aapt2
Z=/work/out/host/linux-x86/bin/zipalign
cd /tmp/rro22
"$A" compile --dir res -o compiled.zip
"$A" link -o unsigned.apk \
    -I framework-res.apk \
    --manifest AndroidManifest.xml \
    --min-sdk-version DEV \
    --target-sdk-version DEV \
    --version-code 37 \
    --version-name DEV \
    -0 arsc \
    --no-auto-version \
    compiled.zip
"$Z" -f -p 4 unsigned.apk aligned.apk
"$Z" -c -p 4 aligned.apk
echo "=== NEW RESOURCES ==="
"$A" dump resources aligned.apk
echo "=== NEW MANIFEST ==="
"$A" dump xmltree aligned.apk --file AndroidManifest.xml
echo "=== DIFF power_profile.xml XMLTREE VS V21 ==="
"$A" dump xmltree fw_v21.apk --file res/xml/power_profile.xml > pp_old.txt
"$A" dump xmltree aligned.apk --file res/xml/power_profile.xml > pp_new.txt
diff -u pp_old.txt pp_new.txt && echo "POWER_PROFILE_XMLTREE_IDENTICAL=1"
INNER

unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
  L=/var/tmp/role47-01a293b9/ubuntu
  mount --bind "$L" "$L"
  mount -t proc -o nosuid,nodev,noexec proc "$L/proc"
  exec < /tmp/inside_rro22.sh
  cd "$L"
  pivot_root . mnt
  cd /
  /bin/umount -l /mnt
  exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/home/ui47 LANG=C.UTF-8 LC_ALL=C.UTF-8 USER=ui47 /usr/sbin/chroot --userspec=1000:1000 / /bin/sh -s
'
cp "$L/tmp/rro22/aligned.apk" "$SC/TB371FCFramework_v22_unsigned.apk"
cp "$L/work/build/make/target/product/security/testkey.pk8" "$SC/testkey.pk8"
cp "$L/work/build/make/target/product/security/testkey.x509.pem" "$SC/testkey.x509.pem"
rm -f /tmp/inside_rro22.sh
rm -rf "$L/tmp/rro22"
ls -la "$SC/TB371FCFramework_v22_unsigned.apk"
