#!/usr/bin/env bash
# One M1 boot change only, with the deployed AIDL vendor kept intact.
set -euo pipefail
test "$#" -eq 3
here=$(dirname "$(realpath "$0")")
boot=$(realpath "$1")
vendor=$(realpath "$2")
audit="$here/../audio/m1/audit-labels.py"
mkdir "$3"
cd "$3"
sha256sum -c <<SUMS
a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17  $boot
735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c  $vendor
SUMS
member=bin/vendor-overlay.erofs
unpack_bootimg --boot_img "$boot" --out orig > header
gzip -dc orig/ramdisk | cpio --quiet -i --to-stdout "./$member" "$member" > original.erofs
echo '0179dcf90de3aacc68a0667300272c3013413c4d6b516f5d5bfd239339f51e00  original.erofs' | sha256sum -c -
mkdir -p physical/vendor original/vendor stage/vendor check/vendor
mount -t erofs -o loop,ro "$vendor" physical/vendor
trap 'umount physical/vendor' EXIT
python3 "$audit" physical/vendor
mount -t erofs -o loop,ro original.erofs original/vendor
trap 'umount original/vendor; umount physical/vendor' EXIT
cp -a original/vendor/. stage/vendor/
python3 "$here/migrate-ufs.py" stage original/vendor stage/vendor
python3 "$audit" stage/vendor
mkfs.erofs -zlz4hc -U 14ddc8d1-6101-4d97-a791-b6903d520f00 -T 1230768000 --mount-point=/vendor updated.erofs stage/vendor > mkfs.log
fsck.erofs updated.erofs
mount -t erofs -o loop,ro updated.erofs check/vendor
trap 'umount check/vendor; umount original/vendor; umount physical/vendor' EXIT
python3 "$audit" check/vendor
python3 "$here/migrate-ufs.py" verify original/vendor check/vendor
bash "$here/../repack-member.sh" "$boot" "$member" updated.erofs pack
cmp pack/verify-rd/bin/tb371fc-android-guard pack/before/bin/tb371fc-android-guard
sha256sum pack/boot.img
