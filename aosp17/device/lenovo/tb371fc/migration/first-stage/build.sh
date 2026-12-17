#!/bin/bash
# M2. Use Android first stage init and libmodprobe, without a shell as PID 1.
set -euo pipefail
test "$#" = 4
venus=$(realpath "$4")
ion=$(realpath "$3")
src=$(dirname "$(realpath "$0")")
image=$(realpath "$1")
mkdir "$2"
cd "$2"
export LC_ALL=C
umask 022
echo "7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191  $image" | sha256sum -c -
unpack_bootimg --boot_img "$image" --out orig --format=mkbootimg > base.args
# Compile the board resource delta and prove that removing it restores
# all original DT bytes, including phandles and memory reservations.
dtc -I dtb -O dts -o board.dts orig/dtb 2>decompile.log
dtc -I dts -O dtb -o replay.dtb board.dts 2>before.log
cmp orig/dtb replay.dtb
cat "$src/pm8150-rtc.dtsi" >>board.dts
dtc -I dts -O dtb -o board.dtb board.dts 2>after.log
diff -u before.log after.log
echo '/delete-node/ &{/soc@0/spmi@c440000/pmic@0/rtc@6000};' >>board.dts
dtc -I dts -O dtb -o stripped.dtb board.dts 2>remove.log
cmp orig/dtb stripped.dtb

mkdir input rd audit
(cd input; gzip -dc ../orig/ramdisk | cpio -idm --quiet --no-absolute-filenames)
sha256sum -c <<'SUM'
ddba36e4fc7840a71bbab7ff05f0564cee118e4ae15b9a2974c638b1f96acdb3  input/android-init
c84ca2f8117a4ff499f5f385e68970326419d2d43ef19e944db4ceae8b608e3f  input/fstab.tb371fc
SUM
mkdir -p rd/{dev,mnt,proc,sys,system,vendor,metadata,second_stage_resources,debug_ramdisk,lib/modules}
cp -a input/dev/{console,kmsg,null} rd/dev/
install -m 0755 input/android-init rd/init
cp -a input/lib/firmware rd/lib/
sed '/^tb371fc-vendor-ram \/vendor overlay /d' input/fstab.tb371fc >rd/fstab.tb371fc
test "$(wc -l <rd/fstab.tb371fc)" = 4
grep -Fx 'vendor /vendor erofs ro wait,slotselect,logical,first_stage_mount,avb' rd/fstab.tb371fc

# Keep load order and select the compiled board modules explicitly.
echo "828503aee94cc405bb91bdbc01b20a1251483e023abd6bd12b248add891bfbd7  $ion" | sha256sum -c -
sha256sum -c <<SUM
5056e87ba7cf9582a7ca7f9809c6513e17c427c730bbb981975a268a36b6d15f  $venus/venus-core.ko
22eabe3a3206e69359a088fc133642796335003564e48a474a3f4cb652d96985  $venus/venus-dec.ko
SUM
mkdir input/compiled
install -m 0644 "$venus/venus-core.ko" "$venus/venus-dec.ko" input/compiled/
install -m 0644 "$ion" input/compiled/tb371fc_qseecom_compat.ko
mod=rd/lib/modules
while read -r path; do
    test -f "input/$path"
    name=$(basename "$path")
    test ! -e "$mod/$name"
    install -m 0644 "input/$path" "$mod/$name"
    echo "$name"
done < "$src/modules.list" > "$mod/modules.load"

# Android's build-image-kernel-modules-depmod uses a 0.0 staging tree.
staging=deps/lib/modules/0.0
mkdir -p "$staging/lib/modules"
cp "$mod"/*.ko "$staging/lib/modules/"
touch "$staging"/modules.{order,builtin,builtin.modinfo}
depmod -b deps 0.0
sed -E 's@(^| )lib/modules/@\1/lib/modules/@g' "$staging/modules.dep" > "$mod/modules.dep"
cp "$staging"/modules.{alias,softdep} "$mod/"
python3 - <<'PY'
from pathlib import Path
m = Path("rd/lib/modules")
order = (m / "modules.load").read_text().splitlines()
index = {"/lib/modules/" + s: i for i, s in enumerate(order)}
assert len(index) == len(order) == 101
seen = set()
for line in (m / "modules.dep").read_text().splitlines():
    key, dependencies = line.split(":")
    seen.add(key)
    for dep in dependencies.split():
        assert index[dep] < index[key], (key, dep)
assert seen == index.keys()
print("first-stage modules", len(index))
PY
find rd -exec touch -h -d @1230768000 {} +
(cd rd; find . -print0 | sort -z | cpio --null --quiet -o -H newc --reproducible --owner=0:0) | gzip -n -9 > ramdisk
python3 - <<'PY'
from pathlib import Path
import shlex, subprocess
args = shlex.split(Path("base.args").read_text())
assert args[args.index("--header_version")+1] == "2"
subprocess.run(["mkbootimg", *args, "-o", "replay.img"], check=True)
args[args.index("--dtb")+1] = "board.dtb"
args[args.index("--ramdisk")+1] = "ramdisk"
subprocess.run(["mkbootimg", *args, "-o", "boot.img"], check=True)
PY
cmp "$image" replay.img
unpack_bootimg --boot_img boot.img --out verify --format=mkbootimg > check.args
sed 's@verify/@orig/@g' check.args | cmp - base.args
cmp orig/kernel verify/kernel
cmp board.dtb verify/dtb
cmp ramdisk verify/ramdisk
(cd audit; gzip -dc ../verify/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp input/android-init audit/init
cmp rd/fstab.tb371fc audit/fstab.tb371fc
diff -qr rd/lib audit/lib
test ! -e audit/bin
test "$(stat -c%s boot.img)" -le 100663296
stat -c '%n %s' boot.img
sha256sum verify/kernel verify/dtb verify/ramdisk boot.img
