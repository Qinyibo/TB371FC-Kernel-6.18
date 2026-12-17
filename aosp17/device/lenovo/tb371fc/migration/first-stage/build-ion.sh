#!/bin/bash
# Rebuild the first-stage ION provider against the booted ACK build.
set -euo pipefail
test "$#" = 3
src=$(realpath "$1")
obj=$(realpath "$2")
mod=$(realpath -m "$3")
root=$(realpath "$(dirname "$0")/../../../../../..")
name=tb371fc_qseecom_compat
mkdir "$mod"
cd "$mod"
tr -d '\r' < "$root/tools/bringup-20261207/fingerprint-gatekeeper-rpmb/$name.c" > "$name.c"
sha256sum -c <<SUM
0795eb7c7331124c8463e8a9b201383e574988b156333c02e07bab4770bc8d4c  $name.c
4ab9a21a70fbf35e8f88245f5ce5bed6a0f83e83d33c1618481ee682ba588f27  $obj/.config
b1b548724988aa24ba4c623432a3f2ce401a474464ed119d94bb656940aec071  $obj/Module.symvers
SUM
clang --version | grep -F r596125
test "$(pahole --version)" = v1.22
echo "obj-m += $name.o" >Makefile
make -C "$src" O="$obj" M="$mod" ARCH=arm64 LLVM=1 \
    KCFLAGS="-Werror -fdebug-prefix-map=$mod=/module" modules
llvm-strip --strip-debug "$name.ko"
sha256sum "$name.ko"
