# TB371FC AOSP 17 application networking

On 2026-12-11 (Asia/Shanghai), the device booted to Android from the
verified RC12 audio-capture boot image and the RC19h AIDL Wi-Fi vendor.
Both ICMP to 223.5.5.5 and DNS plus ICMP to www.baidu.com passed 3/3.
The test did not change the Wi-Fi driver, HAL, routes or firewall rules.

Two issues prevented a normal browser visit:

1. Jelly threw `MissingWebViewPackageException: No WebView installed`.
   The built WebView 149.0.7827.5 system APK was present and declared
   multiArch, but only contained ARM64 JNI. PackageManager reported
   `The multiArch app's native libs don't support all the natively supported ABIs of the device.`
   The original AOSP prebuilt contains both ARM64 and ARM32 JNI and
   installed through normal PackageManager on the test userdebug device.
2. `dumpsys netpolicy` reported `Restricted networking mode: true` and
   Jelly's effective block as `RESTRICTED_MODE` while it was TOP. No
   device owner was configured. Root connected to Baidu over TCP/443,
   but the browser UID failed DNS and timed out against its numeric IP.
   Restoring Android's normal value (`restricted_networking_mode=0`)
   removed the effective block and the same UID connected successfully.
   The origin of the previous persisted value remains unknown.

WebView selected `com.android.webview` 149.0.7827.5 and completed both
RELRO preparations. The installed Jelly browser loaded Baidu and its
own WebView reported the document title and HTTPS status 200, negotiated
HTTP/1.1. This used WebView navigation timing because the device has no
`curl` binary.

The normal test install used the pinned QPR2
`external/chromium-webview/149.0.7827.5/arm64/webview.apk` with SHA-256
`61017c2a3ca20fb7018ae72a5a9303d31bc9c151848bda9d09bc132617049b95`.
Apply [the WebView build patch](../../aosp17/patches/0001-webview-preserve-both-arm-abis.patch)
in `external/chromium-webview` for the next system build. The device
proved the original dual-ABI APK. A clean boot from the rebuilt system
partition has not been exercised yet.
