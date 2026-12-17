#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Apply only to the private copy made by build.sh.
set -euo pipefail
test "$#" -eq 3
here=$(dirname "$(realpath "$0")")
a17=$(realpath "$2")
media=$(realpath "$3")
cd "$1"
apply_board_patch() {
    patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < "$1"
}
apply_board_patch "$here/0003-pogo-detach.patch"
apply_board_patch "$here/0005-lpass-clock-vote.patch"
apply_board_patch "$here/0006-q6afe-tdm-timing.patch"
apply_board_patch "$here/0008-ath11k-scan-boottime.patch"
apply_board_patch "$here/0009-fastrpc-freezable-wait.patch"
power="$a17/kernel/power"
apply_board_patch "$power/0001-power-supply-mm8013-notify.patch"
apply_board_patch "$power/m1/M1-base.diff"
(cd drivers/usb/typec/tcpm/qcom && sha256sum --strict -c "$power/m1/sources.sha256")
apply_board_patch "$power/0002-typec-pm8150b-cc-detach.patch"
apply_board_patch "$power/0003-typec-cc-debounce-sync.patch"
apply_board_patch "$power/0004-typec-apsd-icl.patch"
apply_board_patch "$power/0005-typec-preserve-icl-request.patch"
apply_board_patch "$power/0006-typec-pdphy-reset-per-session.patch"
apply_board_patch "$power/0007-typec-smb5-pd-voltage-allowance.patch"
apply_board_patch "$power/0008-typec-pd-hv-current-guard.patch"
apply_board_patch "$power/0009-typec-smb5-high-current-mode.patch"
# Venus01 shipped the pre-cache KTZ code. Keep display behavior unchanged
# during this transition, and review the newer brightness cache separately.
patch --batch -R --fuzz=0 -p1 < "$a17/patches/0002-ktz8866-1207-android-scale.patch"
(cd "$media" && sha256sum --strict -c "$here/venus.sha256")
while read -r hash file; do
    apply_board_patch "$media/$file"
done < "$here/venus.sha256"
