#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "$0")" && pwd)
project=$here/TB371FC-Kernel-Evolution
root=/var/tmp/tb371fc-evolution-6.18.64/diagnostic
source=$root/source
out=$root/out
tools=$out/scripts/dtc
mkdir -p "$root/audit"
cd "$root/audit"

r5=/mnt/d/TB371FC-release/tb371fc-last-20261116
sha256sum "$r5/boot.img" "$r5/dtbo.img"
python3 "$project/scripts/inspect-dtbo.py" "$r5/dtbo.img" > stock-dtbo-table.json
python3 - "$r5" <<'PY'
from pathlib import Path
import json
import struct
import sys

stock = Path(sys.argv[1])
with (stock / 'boot.img').open('rb') as stream:
    header = stream.read(4096)
assert header[:8] == b'ANDROID!'
fields = ('kernel_size', 'kernel_addr', 'ramdisk_size', 'ramdisk_addr',
          'second_size', 'second_addr', 'tags_addr', 'page_size')
for field, value in zip(fields, struct.unpack_from('<8I', header, 8)):
    print(f'R5 {field} = 0x{value:x}')
print(f'R5 dtb_addr = 0x{struct.unpack_from("<Q", header, 1652)[0]:x}')
cmdline = (header[64:576].split(b'\0')[0] + header[608:1632].split(b'\0')[0])
tokens = cmdline.decode('ascii').split()
print('R5 command line keys:', ' '.join(token.split('=')[0] for token in tokens))
with (stock / 'dtbo.img').open('rb') as stream:
    entries = json.loads(Path('stock-dtbo-table.json').read_text())[0]['entries']
    for index in (2, 7):
        entry = entries[index]
        stream.seek(entry['offset'])
        Path(f'stock-overlay-{index}.dtb').write_bytes(stream.read(entry['length']))
PY

for profile in usb2 usb2-ufs; do
    stem=sm8250-lenovo-tb371fc-$profile
    "$tools/dtc" -q -I dtb -O dts "$out/arch/arm64/boot/dts/qcom/$stem.dtb" > "$profile.dts"
    clang-21 -E -nostdinc -undef -D__DTS__ -x assembler-with-cpp \
        -I "$source/scripts/dtc/include-prefixes" \
        "$source/arch/arm64/boot/dts/qcom/$stem.dts" > "$profile.cpp.dts"
    "$tools/dtc" -q -@ -I dts -O dtb -o "$profile-symbols.dtb" "$profile.cpp.dts"
    for index in 2 7; do
        if "$tools/fdtoverlay" -i "$profile-symbols.dtb" -o "$profile-merged-$index.dtb" \
                "stock-overlay-$index.dtb" > "$profile-overlay-$index.log" 2>&1; then
            printf '%s: stock overlay %s applied offline\n' "$profile" "$index"
        else
            printf '%s: stock overlay %s failed offline\n' "$profile" "$index"
            cat "$profile-overlay-$index.log"
        fi
    done
done

python3 - <<'PY'
from pathlib import Path
import re

def read_node(data, name):
    match = re.search(r'^([\t]+)' + re.escape(name) + r' \{\n(.*?)^\1\};$',
                      data, re.MULTILINE | re.DOTALL)
    assert match is not None, name
    return match.group(2)

profiles = {name: Path(f'{name}.dts').read_text() for name in ('usb2', 'usb2-ufs')}
for profile, data in profiles.items():
    assert 'qcom,msm-id = <0x164 0x20001>;' in data
    assert 'qcom,board-id = <0x00 0x00>;' in data
    wrapper = read_node(data, 'usb@a6f8800')
    controller = read_node(data, 'usb@a600000')
    phy = read_node(data, 'phy@88e3000')
    assert 'qcom,select-utmi-as-pipe-clk;' in wrapper
    assert 'status = "okay";' in wrapper and 'status = "okay";' in phy
    assert 'dr_mode = "peripheral";' in controller
    assert 'maximum-speed = "high-speed";' in controller
    assert 'phy-names = "usb2-phy";' in controller
    assert 'status = "disabled";' in read_node(data, 'mmc@8804000')
    for name in ('ufshc@1d84000', 'phy@1d87000'):
        status = 'okay' if profile == 'usb2-ufs' else 'disabled'
        assert f'status = "{status}";' in read_node(data, name), (profile, name)
    print(f'{profile}: DWC3 peripheral at high-speed, secondary SD controller disabled, UFS {status}')

assert profiles['usb2'].replace('status = "disabled";', 'status = "okay";') != profiles['usb2-ufs']
diffs = [(a.strip(), b.strip()) for a, b in zip(*map(str.splitlines, profiles.values()), strict=True) if a != b]
assert diffs == [('status = "disabled";', 'status = "okay";')] * 2, diffs
print('USB2 and USB2+UFS DTB sources differ only in UFS controller/PHY status.')
PY
