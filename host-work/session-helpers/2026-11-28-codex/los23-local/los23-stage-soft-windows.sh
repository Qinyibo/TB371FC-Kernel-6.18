#!/usr/bin/env bash
set -euo pipefail
source=${TB371FC_SOFT_SECURITY_TRANSPORT:-/var/tmp/tb371fc-los23-local-20261128/soft-security-1/transport}
target=${1:?supply the Windows-visible transport output directory}
mkdir "$target"
cp -- "$source"/{system.gz,vendor.gz,data.gz,transport.sha256} "$target/"
cd "$target"
sha256sum -c transport.sha256
