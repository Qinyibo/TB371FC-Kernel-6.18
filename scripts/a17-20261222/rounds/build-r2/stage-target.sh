#!/bin/sh
set -eu
set -o pipefail
export LC_ALL=C
R=/mnt/e/TB371FC-Repair-1219
P=$R/build-01a291a2-r2
Q=src/drivers/usb/typec/tcpm/qcom
test -f "$Q/qcom_pmic_typec_port.c"
for v in "$@"; do
 case "$v" in base-*|change-*) ;; *) exit 5;; esac
 mkdir "$v"
 cp "$Q"/*.c "$Q"/*.h "$Q"/Makefile "$v/"
 if [ "$v" = "${v#change-}" ];then continue;fi
 (
 cd "$v"
 for patchfile in "$R"/round1/charge/0010-* "$R"/review-01a28ecc/0011-* "$R"/review-01a28ecc/0012-* "$P/10A-after-0012.patch"; do
  tr -d '\r' < "$patchfile" | patch --batch --fuzz=0 --forward --no-backup-if-mismatch -p6
 done
 echo "77fca5b3fe6aa3ecbf97b1c41027d6c247e30cbe1c15761daa65f5d2705cf26b  qcom_pmic_typec_port.c" | sha256sum -c -
 )
done
