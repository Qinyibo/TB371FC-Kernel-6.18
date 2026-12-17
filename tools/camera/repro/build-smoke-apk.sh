#!/usr/bin/env bash
# Build in-memory Camera2 JPEG + AVC client; never installs or runs it.
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo "Usage: ANDROID_SDK_ROOT=... ANDROID_BUILD_TOOLS=... $0 front|rear OUTPUT.apk" >&2
  exit 2
fi
: "${ANDROID_SDK_ROOT:?set Android SDK root}"
: "${ANDROID_BUILD_TOOLS:?set the Android SDK build-tools directory}"
camera="$(cd "$(dirname "$0")/.." && pwd)"
case "$1" in
  front) src="$camera/hi1339-rawcal/camera2-smoke" ;;
  rear) src="$camera/s5k4h7-rawcal/camera2-smoke" ;;
  *) exit 2 ;;
esac
platform="$ANDROID_SDK_ROOT/platforms/android-36/android.jar"
test -s "$platform"
out="$(realpath -m "$2")"
[[ ! -e "$out" ]] || { echo "Refusing to overwrite $out" >&2; exit 3; }
w="$(mktemp -d)"
trap 'rm -rf -- "$w"' EXIT
mkdir "$w/classes" "$w/dex"
javac --release 8 -cp "$platform" -d "$w/classes" "$src/Probe.java"
jar cf "$w/classes.jar" -C "$w/classes" .
"$ANDROID_BUILD_TOOLS/d8" --lib "$platform" --min-api 31 --output "$w/dex" "$w/classes.jar"
"$ANDROID_BUILD_TOOLS/aapt2" link -I "$platform" --manifest "$src/AndroidManifest.xml" -o "$w/unsigned.apk"
(cd "$w/dex" && zip -q -0 "$w/unsigned.apk" classes.dex)
"$ANDROID_BUILD_TOOLS/zipalign" -f 4 "$w/unsigned.apk" "$w/aligned.apk"
# Disposable local key; never touch production or user debug keys.
keytool -genkeypair -alias probe -keystore "$w/probe.p12" -storepass testing123 -keypass testing123 -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=TB371FC Camera2 local diagnostic'
"$ANDROID_BUILD_TOOLS/apksigner" sign --ks "$w/probe.p12" --ks-pass pass:testing123 --out "$out" "$w/aligned.apk"
"$ANDROID_BUILD_TOOLS/apksigner" verify "$out"
