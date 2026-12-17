#!/usr/bin/env bash
set -euo pipefail

reboot_helper=
if [[ ${1:-} = --unattended ]]; then
    reboot_helper=$(realpath -e -- "$2")
    shift 2
fi
if (( $# != 6 )); then
    printf 'Usage: %s [--unattended reboot-helper] Image board.dtb busybox gen_init_cpio mkbootimg-checkout output.img\n' "$0" >&2
    exit 2
fi

script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
kernel=$(realpath -e -- "$1")
dtb=$(realpath -e -- "$2")
busybox=$(realpath -e -- "$3")
gen_init_cpio=$(realpath -e -- "$4")
mkbootimg=$(realpath -e -- "$5")
output=$(realpath -m -- "$6")

if [[ -e "$output" ]]; then
    printf 'Output already exists: %s\n' "$output" >&2
    exit 1
fi

if [[ $(od -An -tx1 -j56 -N4 "$kernel" | tr -d ' \n') != 41524d64 ||
      $(od -An -tx1 -N4 "$dtb" | tr -d ' \n') != d00dfeed ]]; then
    printf 'Use an uncompressed ARM64 Image and a standalone board DTB.\n' >&2
    exit 1
fi

printf '%s  %s\n' \
    52151e7f322f926b64049cdaa1410dc3ea6485525e0624b05813791c219ae933 \
    "$busybox" | sha256sum -c -
test "$(git -C "$mkbootimg" rev-parse HEAD)" = 167f905b0c2bf311fedb039e8b30840176750ae8
git -C "$mkbootimg" diff --exit-code HEAD -- mkbootimg.py

stage=$(mktemp -d)
trap 'rm -f -- "$stage"/{busybox,init,files,ramdisk.cpio.gz,boot.img,autoreturn,reboot-helper,module-server}; rmdir -- "$stage"' EXIT
cd "$stage"
cp -- "$busybox" busybox
cp -- "$script_dir/tb371fc-linux618-diagnostic-init.sh" init
cat > files <<'EOF'
dir /bin 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /dev 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/kmsg 0600 0 0 c 1 11
nod /dev/null 0666 0 0 c 1 3
file /init init 0755 0 0
file /bin/busybox busybox 0755 0 0
EOF
if [[ -n $reboot_helper ]]; then
    cp -- "$script_dir/tb371fc-linux618-autoreturn.sh" autoreturn
    cp -- "$reboot_helper" reboot-helper
    cp -- "$script_dir/tb371fc-linux618-modules.sh" module-server
    cat >> files <<'EOF'
file /bin/tb371fc-autoreturn autoreturn 0644 0 0
file /bin/tb371fc-reboot reboot-helper 0755 0 0
file /bin/tb371fc-modules module-server 0644 0 0
EOF
fi
"$gen_init_cpio" -t 0 files | gzip -n -9 > ramdisk.cpio.gz

# Use the load-address fields and page size from the archived TB371FC v2 header.
python3 -B "$mkbootimg/mkbootimg.py" \
    --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 \
    --second_offset 0 --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --os_version 11.0.0 --os_patch_level 2024-02 \
    --cmdline 'console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect efi=noruntime' \
    --kernel "$kernel" --ramdisk ramdisk.cpio.gz --dtb "$dtb" --output boot.img
python3 -B "$script_dir/inspect-boot-v2.py" boot.img
(set -o noclobber; cat boot.img > "$output")
sha256sum -- "$output"
