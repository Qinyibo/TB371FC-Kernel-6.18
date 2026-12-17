#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Recreate the audit without touching any existing output tree or device.
set -euo pipefail
test "$#" -eq 2
here=$(dirname "$(realpath "$0")")
src=$(realpath "$1")
kc=$(realpath -m "$2")
export ARCH=arm64 LLVM=1
test "$(pahole --version)" = v1.22
test "$(make -s -C "$src" kernelversion)" = 6.18.65
mkdir "$kc"
cd "$kc"
mkdir replay merged
cp "$here/c208_defconfig" replay/.config
make -s -C "$src" O="$kc/replay" olddefconfig
make -s -C "$src" O="$kc/gki" gki_defconfig
cp "$here/../unified/tb371fc_defconfig" merged/.config
make -s -C "$src" O="$kc/merged" olddefconfig
(cd merged && sha256sum --strict -c "$here/../unified/config.sha256")
sha256sum -c <<'SUM'
4ab9a21a70fbf35e8f88245f5ce5bed6a0f83e83d33c1618481ee682ba588f27  replay/.config
9aa496efb73d1a1cd732468b2632993706c42e34cd6d475d653ade39a2b9b77d  gki/.config
SUM
"$src/scripts/diffconfig" replay/.config merged/.config > merged.diff
confdir="$kc/replay/scripts/kconfig"
clang -O2 -Wall -Werror -I"$src/scripts/include" -I"$src/scripts/kconfig" -I"$confdir" "$here/symbols.c" "$confdir"/{confdata,expr,lexer.lex,menu,parser.tab,preprocess,symbol,util}.o -o symbols
export srctree="$src" SRCARCH=arm64 CC=clang LD=ld.lld HOSTCC=clang HOSTCXX=clang++ RUSTC=rustc BINDGEN=bindgen KRUSTFLAGS="" KERNELVERSION=6.18.65 PAHOLE=pahole OBJCOPY=llvm-objcopy NM=llvm-nm AR=llvm-ar CLANG_FLAGS="--target=aarch64-linux-gnu -fintegrated-as" CROSS_COMPILE=aarch64-linux-gnu- RUST_LIB_SRC="" LLVM_IAS=1
export PAHOLE_VERSION=122
CC_VERSION_TEXT=$(clang --version |head -1)
export CC_VERSION_TEXT
for obj in replay gki merged; do
(
cd "$obj"
"$kc/symbols" "$src/Kconfig" .config > "$kc/$obj.tsv" 2> "$kc/$obj-parse.log"
test ! -s "$kc/$obj-parse.log"
)
done
python3 -B "$here/audit.py" replay/.config gki/.config merged/.config replay.tsv gki.tsv merged.tsv report
