#!/usr/bin/env bash
set -euo pipefail
archive_image=${1:?supply the Android 16 ARM64 SDK vendor.img}
output=${2:?supply a new path for the raw vendor filesystem}
printf '%s  %s\n' e4ee80db75e7d784c5d28320afc2f0eaa2a554e21f0f8c3c2d0df820148d5954 "$archive_image" | sha256sum -c -
read -r start end <<< "$(sgdisk -p "$archive_image" | awk '$1 == 1 && $NF == "vendor" {print $2, $3}')"
test "$start" = 2048
test "$end" = 192511
test ! -e "$output"
dd if="$archive_image" of="$output" bs=1M iflag=fullblock skip=1 count=93 status=none
printf '%s  %s\n' 9cbf19cdaddff880d3312a09f20518bbb2785cbcf942c5e236b13f468b3c085e "$output" | sha256sum -c -
