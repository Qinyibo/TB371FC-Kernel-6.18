#!/usr/bin/env bash
# Reconstruct only the M1 Type-C module from the prepared kernel tree.
set -euo pipefail
test "$#" = 3
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")/drivers/usb/typec/tcpm/qcom
out=$(realpath "$2")
mkdir "$3"
cd "$3"
sha256sum -c <<CHECK
95258ea2bb24580b014f8de49ff67a8ff00f3a300cb573f444033697ef7ecb84  $out/.config
237925758e7f8f5d1dc8b2d50cf67e7268cdac3a37a61d6e6bc6a12a47880ba8  $out/Module.symvers
CHECK
while read -r hash file; do
    cp "$src/$file" .
done < "$here/sources.sha256"
patch --batch --fuzz=0 -p6 < "$here/M1-base.diff"
sha256sum -c "$here/sources.sha256"
patch --batch --fuzz=0 -p6 < "$here/../0002-typec-pm8150b-cc-detach.patch"
make -s -C "$out" ARCH=arm64 LLVM=1 KCFLAGS="-Werror -fdebug-prefix-map=$PWD=/var/tmp/tb371fc-power-1212a/pd2/fix" M="$PWD" modules
echo '8a2b463ad25f3dece124fabf336e315b0533a66be98a04a824c7293f6b81b936  qcom_pmic_tcpm.ko' | sha256sum -c -
