$ErrorActionPreference = 'Stop'
$sdk = 'D:\capture\TB371FC-JELLY-FIX\android-sdk'
$bt = "$sdk\build-tools\35.0.0"
$jar = "$sdk\platforms\android-36\android.jar"
$w = 'D:\capture\TB371FC-JELLY-FIX\test-handler-app'
Remove-Item -Recurse -Force "$w\src","$w\build" -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$w\src\com\tb371fc\baidutest","$w\build" | Out-Null
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$manifest = @'
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.tb371fc.baidutest" android:versionCode="1" android:versionName="1.0">
    <uses-sdk android:minSdkVersion="26" android:targetSdkVersion="36" />
    <application android:label="TB371FC Scheme Handler">
        <activity android:name=".HandlerActivity" android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="baiduboxapp" />
            </intent-filter>
        </activity>
    </application>
</manifest>
'@
[System.IO.File]::WriteAllText("$w\AndroidManifest.xml", $manifest, $utf8NoBom)

$java = @'
package com.tb371fc.baidutest;
import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;
public class HandlerActivity extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        String u = getIntent() != null && getIntent().getData() != null ? getIntent().getData().toString() : "none";
        Log.i("TB371FC_SCHEME_HANDLER", "LAUNCHED_URL=" + u);
        TextView tv = new TextView(this);
        tv.setText("TB371FC_HANDLER_OPENED: " + u);
        tv.setTextSize(24f);
        setContentView(tv);
    }
}
'@
[System.IO.File]::WriteAllText("$w\src\com\tb371fc\baidutest\HandlerActivity.java", $java, $utf8NoBom)

& javac -source 17 -target 17 -cp $jar -d "$w\build" "$w\src\com\tb371fc\baidutest\HandlerActivity.java"
& "$bt\d8.bat" --lib $jar --output "$w\build" "$w\build\com\tb371fc\baidutest\HandlerActivity.class"
& "$bt\aapt2.exe" link -o "$w\build\unsigned.apk" -I $jar --manifest "$w\AndroidManifest.xml"
python -c "import zipfile; z=zipfile.ZipFile(r'$w\build\unsigned.apk','a'); z.write(r'$w\build\classes.dex','classes.dex'); z.close()"
& "$bt\zipalign.exe" -f 4 "$w\build\unsigned.apk" "$w\build\aligned.apk"
if (!(Test-Path "$w\debug.keystore")) {
    cmd /c "keytool -genkeypair -keystore $w\debug.keystore -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname CN=TB371FC,O=Test,C=CN" 2>&1 | Out-Null
}
& "$bt\apksigner.bat" sign --ks "$w\debug.keystore" --ks-pass pass:android --key-pass pass:android --out 'D:\capture\TB371FC-JELLY-FIX\tb371fc-scheme-handler.apk' "$w\build\aligned.apk"
Get-Item 'D:\capture\TB371FC-JELLY-FIX\tb371fc-scheme-handler.apk' | Select-Object FullName, Length
