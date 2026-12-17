#!/usr/bin/env bash
# Requires source checkouts, an extracted original manifest and a board DTB.
set -eu -o pipefail
base=b8ad652cc34fa69c8871e4264a6b0cfdd0085760
dir=$(cd "$(dirname "$0")" && pwd)
dev=$(realpath "$dir/../..")
out=$(mktemp -d)
echo "Check results $out"
cd "$out"
mkdir -p rpc sensors/etc/init media/etc/vintf goodix camera
git -C "$HEXAGON_SRC" archive 3702396f3ef64a9e56af3aabc4d926f7007dd7ea | tar -x -C rpc
git -C "$BATCH3_SRC" archive "$base" tools/biometrics/goodix-fp/Kbuild tools/biometrics/goodix-fp/tb371fc_goodix_fp.c | tar -x -C goodix
git -C "$BATCH3_SRC" archive "$base" tools/camera/rear-focus/stock-ldoc7/tb371fc_gt9772.c tools/camera/kernel/hi1339/hi1339-raw.c tools/camera/kernel/s5k4h7/s5k4h7.c | tar -x -C camera
cp "$RC19_VENDOR/etc/init/init.tb371fc.adsp.rc" sensors/etc/init/
cp "$MEDIA_SRC/etc/vintf/manifest.xml" media/etc/vintf/
cp -R "$dev/venus" media/
apply_in() {
    git -C "$out/$1" apply --check "$2"
    git -C "$out/$1" apply "$2"
    echo "PASS $1 $(basename "$2")"
}
apply_in rpc "$dir"/01-*/0001*.patch
apply_in rpc "$dir"/01-*/0002*.patch
apply_in sensors "$dir"/01-*/0003*.patch
apply_in media "$dir"/02-*/0001*.patch
apply_in media "$dir"/02-*/0002*.patch
apply_in goodix "$dir"/03-*/0001*.patch
apply_in goodix "$dir"/03-*/0002*.patch
apply_in camera "$dir"/04-*/0001*.patch
apply_in camera "$dir"/04-*/0002*.patch
apply_in camera "$dir"/04-*/0003*.patch
(
    cd rpc
    sed -n 's@^+++ b/\(.*\.c\)$@\1@p' "$dir"/01-*/*.patch | sort -u | xargs gcc -D_GNU_SOURCE -Wall -Werror -fsyntax-only -Iinclude -Ihexagonrpcd
)
host_init_verifier sensors/etc/init/init.tb371fc.adsp.rc
xmllint --noout media/etc/vintf/manifest.xml media/venus/*.xml
python3 - <<'PY'
import xml.etree.ElementTree as ET
assert all(x.findtext('name') != 'android.hardware.media.omx' for x in ET.parse('media/etc/vintf/manifest.xml').iter('hal'))
assert {x.get('name') for x in ET.parse('media/venus/media_codecs_c2.xml').iter('MediaCodec')} == {'c2.v4l2.avc.decoder','c2.v4l2.hevc.decoder'}
PY
dtc -I dtb -O dts -o baseline.dts "$BASE_DTB" 2>unpack.log
cp baseline.dts combined.dts
for group in goodix camera; do
    cat baseline.dts "$group"/arch/arm64/boot/dts/qcom/*.dtsi > "$group.dts"
    cat "$group"/arch/arm64/boot/dts/qcom/*.dtsi >> combined.dts
done
for group in baseline goodix camera combined; do
    dtc -I dts -O dtb -o "$group.dtb" "$group.dts" 2>"$group.log"
    sed -E 's/^.*Warning/Warning/' "$group.log" | sort > "$group.warnings"
    comm -13 baseline.warnings "$group.warnings" > "$group.new"
    if [[ -s "$group.new" ]]; then cat "$group.new"; exit 1; fi
done
test "$(fdtget -ts combined.dtb /goodix_fp compatible)" = goodix,fingerprint
test "$(fdtget -ts combined.dtb /soc@0/cci@ac4f000/i2c-bus@0/camera@10 compatible)" = samsung,s5k4h7
test "$(fdtget -ts combined.dtb /soc@0/cci@ac4f000/i2c-bus@0/focus@c compatible)" = lenovo,tb371fc-gt9772
test "$(fdtget -ts combined.dtb /soc@0/cci@ac50000/i2c-bus@0/camera@20 compatible)" = lenovo,tb371fc-hi1339-raw
test "$(fdtget -ts combined.dtb /soc@0/spmi@c440000/pmic@5/led-controller@d300 compatible)" = 'qcom,pm8150l-flash-led qcom,spmi-flash-led'
echo 'PASS XML, RPC, init and both independent and combined DT checks'
