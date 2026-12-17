#!/bin/bash
# SPDX-License-Identifier: GPL-2.0
# Use the ACK build that produced the booted Image.gz.
set -euo pipefail
test "$#" = 3
src=$(realpath "$1")
obj=$(realpath "$2")
dest=$(realpath -m "$3")
repo=$(realpath "$(dirname "$0")/../../../../..")
mkdir "$dest"
cd "$dest"
mkdir sensor modules
tr -d '\r' < "$repo/tools/camera/kernel/s5k4h7/s5k4h7.c" > sensor/s5k4h7.c
tr -d '\r' < "$repo/tools/camera/kernel/s5k4h7/Makefile" > sensor/Makefile
sha256sum -c <<SUM
f6040da8c5f5b2b740196cda8c5c20ed3a7922bcb71566a1badc3775562b3319  sensor/s5k4h7.c
4ab9a21a70fbf35e8f88245f5ce5bed6a0f83e83d33c1618481ee682ba588f27  $obj/.config
b1b548724988aa24ba4c623432a3f2ce401a474464ed119d94bb656940aec071  $obj/Module.symvers
94228c425da66e115aa574f53c5ed547263c81e5e5f258aeb722852f343ba1e1  $obj/arch/arm64/boot/Image.gz
SUM
clang --version | grep -F r596125
test "$(pahole --version)" = v1.22
make -C "$src" O="$obj" ARCH=arm64 LLVM=1 M="$dest/sensor" \
    KCFLAGS="-Werror -fdebug-prefix-map=$dest/sensor=/module" modules
install -m 0644 "$obj/drivers/"{clk/qcom/camcc-sm8250,i2c/busses/i2c-qcom-cci,media/common/videobuf2/videobuf2-dma-sg,media/platform/qcom/camss/qcom-camss}.ko sensor/s5k4h7.ko modules/
cd modules
for f in *.ko; do
    test "$(modinfo -F vermagic "$f")" = "$(modinfo -F vermagic s5k4h7.ko)"
    llvm-strip --strip-debug "$f"
done
LC_ALL=C sha256sum *.ko
