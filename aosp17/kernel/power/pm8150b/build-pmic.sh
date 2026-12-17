#!/usr/bin/env bash
# Offline TB371FC M1 boot-v2 delta. No flashing or device access.
set -euo pipefail
test "$#" -eq 3
base=$(realpath "$1")
src=$(realpath "$2")
here=$(dirname "$(realpath "$0")")
mkdir "$3"
cd "$3"
echo "37f146cb316808ccfc0203c012e9436870b27e96d67a4fd298001152593d047e  $base" | sha256sum -c -
unpack_bootimg --boot_img "$base" --out orig --format=mkbootimg > base.args
dtc -I dtb -O dts -o base.dts orig/dtb 2> decompile.log
dtc -I dts -O dtb -o roundtrip.dtb base.dts 2> baseline.log
cmp orig/dtb roundtrip.dtb
cpp -P -nostdinc -undef -D__DTS__ -x assembler-with-cpp -I "$src/include" "$here/tb371fc-pm8150b.dtsi" > pmic.dtsi
cat base.dts pmic.dtsi > board.dts
dtc -I dts -O dtb -o board.dtb board.dts 2> compile.log
diff -u <(sed 's/^base.dts:/input:/' baseline.log) <(sed 's/^board.dts:/input:/' compile.log)
# Verify all unrelated bytes, including phandles and memory reservations.
cp board.dts check.dts
echo '/delete-node/ &{/soc@0/spmi@c440000/pmic@2};' >> check.dts
dtc -I dts -O dtb -o stripped.dtb check.dts 2> strip.log
cmp orig/dtb stripped.dtb

echo 'e54e6fe818d03be707630b3ff049487ce7018b662e3f844ef5f358dffd05eb65  board.dtb' | sha256sum -c -
mkdir rd
(cd rd; gzip -dc ../orig/ramdisk | cpio --quiet -idm --no-absolute-filenames)
sub=rd/bin/tb371fc-subsys
sha256sum -c <<SUM
342921d7c75b2ee5a9c6a26c034e9c3574545ebe877cb15896c301986c1be177  $sub/tb371fc_pmic2_pd.ko
aba1e941cf2fcae93b10d0184d404237c66d91e413a543fe857e24a429209b73  $sub/modules.load
SUM

# Restore directory and link timestamps from newc after extraction.
# Require a byte-exact archive replay before retiring the dynamic provider.
repack() {
    python3 - "$1" <<'PY'
import gzip, os, sys
from pathlib import Path
with gzip.open("orig/ramdisk", "rb") as src:
    while True:
        header = src.read(110)
        if header[:6] != b"070701":
            sys.exit("expected newc archive")
        mtime = int(header[46:54], 16)
        size = int(header[54:62], 16)
        length = int(header[94:102], 16)
        name = src.read(length)[:-1].decode()
        if name == "TRAILER!!!":
            break
        if name != sys.argv[1]:
            os.utime(Path("rd") / name, (mtime, mtime), follow_symlinks=False)
        src.seek((-(110 + length)) % 4 + size + (-size) % 4, 1)
PY
    (cd rd; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -o -H newc --reproducible) | gzip -n -9 > "$2"
}
repack "" replay.gz
cmp orig/ramdisk replay.gz
rm "$sub/tb371fc_pmic2_pd.ko"
sed -i '/^tb371fc_pmic2_pd\.ko$/d' "$sub/modules.load"
repack bin/tb371fc-subsys/tb371fc_pmic2_pd.ko ramdisk
python3 - <<'PY'
from pathlib import Path
import shlex, subprocess, sys
args = shlex.split(Path("base.args").read_text())
if args[args.index("--header_version")+1] != "2":
    sys.exit("not a v2 boot image")
subprocess.run(["mkbootimg", *args, "-o", "replay.img"], check=True)
args[args.index("--dtb")+1] = "board.dtb"
args[args.index("--ramdisk")+1] = "ramdisk"
subprocess.run(["mkbootimg", *args, "-o", "boot.img"], check=True)
PY
cmp "$base" replay.img
unpack_bootimg --boot_img boot.img --out verify --format=mkbootimg > check.args
sed 's@verify/@orig/@g' check.args | cmp - base.args
cmp orig/kernel verify/kernel
cmp board.dtb verify/dtb
cmp ramdisk verify/ramdisk
test "$(stat -c%s boot.img)" -le 100663296
stat -c '%n %s' boot.img
sha256sum verify/kernel verify/dtb verify/ramdisk boot.img
