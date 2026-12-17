#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128/sdk-vendor-audit
cd "$base"
image=vendor.ext4
bin=android.hardware.security.keymint-service
debugfs -R "dump /bin/hw/$bin $bin" "$image"
llvm-readelf-21 -h -d "$bin" | grep -E 'Machine:|NEEDED'
debugfs -R "cat /etc/init/$bin.rc" "$image"
debugfs -R "cat /etc/vintf/manifest/$bin.xml" "$image"
sha256sum "$bin"
