#!/usr/bin/env bash
# Verify one pinned M1 vendor transition on WSL ext4.
set -euo pipefail
test "$#" = 6
tools=$(dirname "$(realpath "$0")")
src="$1"
kind="$2"
case "$kind" in usb|thermal) ;; *) exit 2 ;; esac
base=$(realpath "$3")
binary=$(realpath "$4")
audit=$(realpath "$5")
mkdir "$6"
cd "$6"
sha256sum -c <<SUM
$base_sha  $base
$binary_sha  $binary
SUM
host_init_verifier "$src/${kind}.rc"
assemble_vintf -i "$src/${kind}.xml" -o assembled.xml
mkdir -p orig/vendor stage/vendor check/vendor
mount -t erofs -o loop,ro "$base" orig/vendor
trap 'umount orig/vendor' EXIT
sha256sum -c "$src/$kind-base.sha256"
cp -a orig/vendor/. stage/vendor/
python3 "$tools/aidl-delta.py" stage "$src" "$binary" "$kind"
python3 "$audit" stage/vendor
mkfs.erofs -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor vendor-${kind}.img stage/vendor > mkfs.log
test "$(stat -c %s vendor-${kind}.img)" -le 580661248
fsck.erofs vendor-${kind}.img
mount -t erofs -o loop,ro vendor-${kind}.img check/vendor
trap 'umount check/vendor; umount orig/vendor' EXIT
python3 "$audit" check/vendor
python3 "$tools/aidl-delta.py" verify "$src" "$binary" "$kind"
stat -c '%s bytes' vendor-${kind}.img
sha256sum vendor-${kind}.img
