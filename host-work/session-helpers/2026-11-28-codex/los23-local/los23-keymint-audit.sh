#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128
workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
vendor=${1:-$workspace/work/los23-inputs/sdk/vendor-reference.img}
cd "$base/tools"
for pkg in android-*.deb; do dpkg-deb -x "$pkg" .; done
cd "$base"
mkdir -p sdk-vendor-audit
cd sdk-vendor-audit
test "$(stat -c '%s' "$vendor")" = 99614720
sha256sum "$vendor"
file "$vendor"
lib=$base/tools/usr/lib/x86_64-linux-gnu/android
tool=$base/tools/usr/bin/simg2img
if file -b "$vendor" | grep -q 'Android sparse image'; then
    LD_LIBRARY_PATH="$lib:${LD_LIBRARY_PATH:-}" "$tool" "$vendor" vendor.raw
else
    ln -sfn -- "$vendor" vendor.raw
fi
if file -Lb vendor.raw | grep -q 'DOS/MBR'; then
    read -r start end <<< "$(sgdisk -p vendor.raw | awk '$1 == 1 && $NF == "vendor" {print $2, $3}')"
    test "$start" = 2048
    test "$end" = 192511
    dd if=vendor.raw of=vendor.ext4 bs=512 iflag=fullblock skip="$start" count="$((end - start + 1))" status=none
else
    ln -sfn vendor.raw vendor.ext4
fi
file vendor.ext4
for path in /bin/hw /etc/init /etc/vintf/manifest; do
    debugfs -R "ls -p $path" vendor.ext4 | grep -Ei 'keymint|keymaster|gatekeeper|security' || :
done
