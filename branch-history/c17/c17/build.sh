#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Offline source builds only. Each invocation owns a NEW directory.
set -euo pipefail
[[ $# == 4 ]] || { echo "usage: $0 A|B1R|U1|U1D|U2|ICE ACK_ARCHIVE_OR_GIT_DIR firmware_dir NEW_WORK" >&2; exit 2; }
variant=$1
ack=$(realpath "$2")
fw=$(realpath -s "$3")
here=$(dirname "$(realpath "$0")")
unified=$here/../aosp17/kernel/unified
case $variant in A|B1R|U1|U1D|U2|ICE) ;; *) exit 2;; esac
base=c22205f6c5bc5c483d45ffd8d39340a505976a2a
if [[ -d $ack ]]; then
    export GIT_NO_REPLACE_OBJECTS=1
    test "$(git -C "$ack" rev-parse "$base^{tree}")" = 95c88279d9ec7b5951c0dabe8a4d654500258518
else
    echo "cdd5be57f97d90d00b8366de59aa527c4d49d5f6aff83fc08812e635e778c389  $ack" | sha256sum -c -
fi
(cd "$fw" && sha256sum --strict -c "$unified/../config-audit/firmware.sha256")
(cd "$here" && sha256sum --strict --quiet -c inputs.sha256)
mkdir "$4"
cd "$4"
mkdir k obj
if [[ -d $ack ]]; then
    git -C "$ack" archive --format=tar "$base" | tar -x -C k
else
    tar xzf "$ack" -C k
fi
python3 "$here/ack_tree.py" k >ack-tree.txt
grep -Fx '91912 4c5f6eecae9d5871a16adacdbb277097ab225c2effae6e17b18bbf0f23bc21a3' ack-tree.txt
cp -a "$here/ksu" .
ln -s ../../ksu k/drivers/kernelsu
apply() { patch --no-backup-if-mismatch --batch --forward --fuzz=0 -d k -p1 < "$1"; }
apply "$here/patches/01-slate41.patch"
cp "$here/slate41.config" obj/.config
if [[ $fw != /root/display417/firmware ]]; then
    k/scripts/config --file obj/.config --set-str EXTRA_FIRMWARE_DIR "$fw"
fi
export ARCH=arm64 LLVM=1 LOCALVERSION=
export PATH=/usr/lib/llvm-22/bin:$PATH
clang --version | grep -F '22.1.8'
export KBUILD_BUILD_VERSION=41 KBUILD_BUILD_USER=root KBUILD_BUILD_HOST=wzRLKK
export KBUILD_BUILD_TIMESTAMP='Wed Dec 16 22:39:56 CST 2026'
if [[ $variant == A ]]; then
    export MAKEFILES="$here/temp-meta.mk"
else
    export KBUILD_BUILD_USER=slate KBUILD_BUILD_HOST=tb371fc
    export KBUILD_BUILD_TIMESTAMP='Thu Dec 17 16:00:00 CST 2026'
    apply "$here/patches/02-rc3.patch"
    apply "$here/patches/03-hi1339.patch"
    apply "$here/patches/06-tfa-guard.patch"
    apply "$here/patches/07-slate-qs.patch"
    apply "$here/patches/08-oot-strict.patch"
    apply "$here/patches/09-pogo.patch"
    apply "$unified/0001-ack-genksyms-private-hooks.patch"
    apply "$unified/0006-q6afe-tdm-timing.patch"
    apply "$unified/0008-ath11k-scan-boottime.patch"
    k/scripts/config --file obj/.config -e UHID
    case $variant in
        B1R) export KBUILD_BUILD_VERSION=42 ;;
        U1) export KBUILD_BUILD_VERSION=43; apply "$here/patches/04-ufs-response.patch" ;;
        U1D) export KBUILD_BUILD_VERSION=45; apply "$here/patches/04-ufs-response.patch"; apply "$here/patches/10-ufs-window.patch" ;;
        U2) export KBUILD_BUILD_VERSION=46; apply "$here/patches/04-ufs-response.patch"; apply "$here/patches/11-ufs-response.patch" ;;
        ICE) export KBUILD_BUILD_VERSION=44; apply "$here/patches/05-sm8250-ice-binding.patch"; k/scripts/config --file obj/.config -e SCSI_UFS_CRYPTO ;;
    esac
    cp -a "$here/oot" .
    patch --no-backup-if-mismatch --batch --forward --fuzz=0 -p1 -o oot/oplus_vnet.c oot/original.c <oot/vnet.patch
    cp k/net/key/af_key.c k/net/netfilter/{xt_policy,xt_u32}.c k/drivers/usb/typec/mux/ps5169.c oot/
    cp k/drivers/leds/{led-class-flash,flash/leds-qcom-flash}.c oot/
    cp "$here/../tools/audio/qs/tb371fc_firstcard_listen.c" oot/
    cp "$here/../tools/bringup-20261207/fingerprint-gatekeeper-rpmb/sg.c" oot/
    (cd oot && awk '$2 ~ /^\.\/(sg|card|flash)\// {sub(/^\.\/[^/]+\//,"",$2);print $1"  "$2}' "$unified/sources.sha256" | sha256sum --strict -c -)
fi
# Use the version inputs recorded in the archived build, never network metadata.
build() {
    make -C k O="$PWD/obj" -j"${JOBS:-8}" GIT_BIN=false CURL_BIN=false GITHUB_COMMITS=4008 "$@"
}
build olddefconfig
build Image.gz qcom/sm8250-lenovo-tb371fc-ufs.dtb modules
# A combined Image/modules build may only emit Module.symvers.
awk '$3 == "vmlinux"' obj/Module.symvers >obj/kernel-exports.tsv
test -s obj/kernel-exports.tsv
if [[ $variant != A ]]; then
    build M="$PWD/oot" KCFLAGS="-fmacro-prefix-map=$PWD/k/=" modules
    obj/scripts/dtc/dtc -qq -I dts -O dtb "$here/rc3.dts" -o rc3.dtb
    echo '0e3c25cbfaa5d98ec1d30c194b03d64ae7e666cd091cd6e7cdc803ca75c8d229  rc3.dtb' | sha256sum -c -
    if [[ $variant == ICE ]]; then
        obj/scripts/dtc/dtc -qq -I dts -O dtb "$here/ice.dts" -o ice.dtb
        echo '4c5f218680409c4e9061f70270f8fb8d676a093a08c227a112c3bc8fc5179c49  ice.dtb' | sha256sum -c -
    fi
    python3 "$here/gate.py" "$variant" obj oot >modules.tsv
fi
sha256sum obj/{.config,Module.symvers,kernel-exports.tsv,arch/arm64/boot/Image.gz} >build.sha256

if [[ $variant != A ]]; then
    sha256sum rc3.dtb oot/Module.symvers modules.tsv >>build.sha256
    if [[ $variant == ICE ]]; then
        sha256sum ice.dtb >>build.sha256
    fi
fi
