#!/system/bin/sh
# Execute via: adb -s YOUR_TB371FC_SERIAL shell sh -s < tools/biometrics/live_readonly.sh
# No file is placed on the device; no changes, biometric data, enrollment IDs, or raw logs.
set -eu
compatible="$(tr '\000' '\n' < /proc/device-tree/compatible)"
case "$compatible" in
  *tb371fc*) ;;
  *) echo 'Not a verified TB371FC board; stopping.' >&2; exit 2 ;;
esac
echo "boot_completed=$(getprop sys.boot_completed)"
echo "kernel=$(uname -r)"
echo "selinux=$(getenforce 2>/dev/null || true)"
for p in init.svc.vendor.fps_hal init.svc.vendor.qseecomd init.svc.qseecomd; do
  printf '%s=%s\n' "$p" "$(getprop "$p")"
done
for f in /dev/goodix_fp /dev/qseecom /dev/tee0 /dev/teepriv0 /dev/ion; do
  if [ -e "$f" ]; then ls -lZ "$f"; else printf '%s missing\n' "$f"; fi
done
pm list features | grep -Ei 'feature:android.hardware.(fingerprint|biometrics.face)' || true
if command -v timeout >/dev/null 2>&1; then
  timeout 8 lshal 2>/dev/null | grep -Ei 'IBiometrics(Fingerprint|Face)|IGoodixFingerprintDaemon|IQSEECom|IGatekeeper' || true
  timeout 8 service list | grep -Ei 'IFingerprint|IFace|IGatekeeper|IKeyMintDevice' || true
fi
