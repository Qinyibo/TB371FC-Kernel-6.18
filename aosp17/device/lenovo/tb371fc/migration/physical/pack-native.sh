#!/bin/bash
set -euo pipefail
test "$#" = 9
src=$(dirname "$(realpath "$0")")
vendor=$(realpath "$1")
media=$(realpath "$2")
audit=$(realpath "$3")
manager=$(realpath "$5")
codec=$(realpath "$6")
camera=$(realpath "$7")
crypto=$(realpath "$8")
power=$(realpath "$9")
mkdir "$4"
cd "$4"
sha256sum -c <<SUM
a089ce777ab85af0eb41e912bb48740b200a191d9cd7a74ea8b5c32e3be3e2be  $crypto
7cc96dde56faddd5476e432a64d34b8673c1b6afc78f48fc7906bdc2107b1c59  $manager
95fe73ba0b760c0c28838802835d71960699fd67dc3c49e2e083d021c3e28ab7  $vendor
2a422899aefc74c9d78aaa6e97019076828656c30c47370828d612d0bae03c0f  $media
SUM
mkdir -p orig/vendor upper check/vendor
mount -t erofs -o loop,ro "$vendor" orig/vendor
trap 'umount orig/vendor' EXIT
mount -t erofs -o loop,ro "$media" upper
trap 'umount upper; umount orig/vendor' EXIT
python3 "$src/stage.py" "$manager" "$codec" "$camera" "$crypto" "$power" > stage.log
python3 "$audit" stage/vendor
# The AOSP host table excludes proprietary HIDL descriptors (e.g. IPostProcService).
# Check every new/changed RC, including imported hw/ files, without fake interfaces.
find stage/vendor/etc/init -name '*.rc' | LC_ALL=C sort > all-rc.list
while read -r rc; do
    before=orig/vendor/${rc#stage/vendor/}
    if [ -f "$before" ] && cmp -s "$before" "$rc"; then continue; fi
    echo "verify $rc"
    host_init_verifier -p stage/vendor/etc/passwd "$rc"
done < all-rc.list
fragments=$(find stage/vendor/etc/vintf/manifest -name '*.xml' | LC_ALL=C sort | paste -sd:)
assemble_vintf -i "stage/vendor/etc/vintf/manifest.xml:$fragments" -o merged.xml
mkfs.erofs -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor vendor-native.img stage/vendor > mkfs.log
stat -c '%s %n' vendor-native.img
test "$(stat -c %s vendor-native.img)" -le 580661248
fsck.erofs vendor-native.img
mount -t erofs -o loop,ro vendor-native.img check/vendor
trap 'umount check/vendor; umount upper; umount orig/vendor' EXIT
python3 "$audit" check/vendor
test check/vendor/etc/fstab.qcom -ef check/vendor/etc/fstab.tb371fc
sha256sum vendor-native.img
