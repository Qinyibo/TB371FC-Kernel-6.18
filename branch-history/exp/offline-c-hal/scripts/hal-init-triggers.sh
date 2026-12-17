#!/bin/bash
# Print the trigger blocks and their start/stop/exec actions from vendor init rc.
# Read-only.
set -euo pipefail
ROOT="${1:?usage: init-triggers.sh <vendor-tree-root>}"
cd "$ROOT"
for f in etc/init/hw/init.qcom.rc etc/init/hw/init.target.rc etc/init/hw/init.qcom.usb.rc etc/init/hw/init.qti.ufs.rc etc/init/hw/init.qcom.factory.rc; do
  [ -f "$f" ] || continue
  echo "===== $f"
  awk '
    /^on[ \t]/ { ev=$0; sub(/[ \t]+$/, "", ev); print ev; next }
    /^service[ \t]/ { print "  service " $2; next }
    /^[ \t]+(start|class_start|class_stop|exec_start|stop|exec|enable|setprop)[ \t]/ {
      line=$0; sub(/^[ \t]+/, "    ", line); print line
    }
  ' "$f"
done
