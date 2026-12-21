from pathlib import Path
import re
import sys


linux, ack, diagnostic = [Path(arg) for arg in sys.argv[1:]]
board = Path('arch/arm64/boot/dts/qcom')
name = 'sm8250-lenovo-tb371fc'
base = f'{name}.dts'
display = linux / board / f'{name}-native-display.dtsi'
usb = linux / board / f'{name}-usb2.dts'
touch = linux / board / f'{name}-touch.dtsi'

display_source = display.read_text()
usb_source = (diagnostic / board / usb.name).read_text()
touch_source = (ack / board / touch.name).read_text()

def strip_once(source, contents):
    assert source.count(contents) == 1, contents
    return source.replace(contents, '', 1)


power_pattern = r'\n\t\tvreg_s5a: smps5 \{\n(?:\t{3}.*\n)+\t\t\};\n'
power_match = re.search(power_pattern, usb_source)
assert power_match is not None
s5_node = power_match.group()
power_supplies = '\t\tvdd-l7-l12-l14-l15-supply = <&vreg_s5a>;\n\t\tvdd-s5-supply = <&vph_pwr>;\n'
power_path = f'{name}-s5a.dtsi'
power = ('// SPDX-License-Identifier: BSD-3-Clause\n\n&apps_rsc {\n\tregulators-0 {\n'
         + power_supplies + s5_node + '\t};\n};\n')

display_source = strip_once(display_source, f'#include "{base}"\n')
display_source = strip_once(display_source, power_supplies.replace('vreg_s5a', 'display_s5a'))
display_source = strip_once(display_source, s5_node.replace('vreg_s5a: ', 'display_s5a: '))
usb_source = strip_once(strip_once(usb_source, power_supplies), s5_node)
usb_source = usb_source.replace(f'#include "{base}"', f'#include "{base}"\n#include "{power_path}"')
touch_source = strip_once(touch_source, f'#include "{name}-usb2-ufs.dts"\n')

(linux / board / power_path).write_text(power)
display.write_text(display_source)
usb.write_text(usb_source)
touch.write_text(touch_source)

makefile = linux / board / 'Makefile'
contents = makefile.read_text()
anchor = f'dtb-$(CONFIG_ARCH_QCOM)\t+= {name}.dtb\n'
assert contents.count(anchor) == 1
profiles = ['usb2']
for variant, firmware in {'tianma': 'novatek_ts_tm_fw_6.bin', 'boe': 'novatek_ts_fw_boe_6.bin'}.items():
    display_path = linux / board / f'{name}-display-{variant}.dts'
    inc = f'#include "{display.name}"'
    prefix, settings = display_path.read_text().split(inc, 1)
    display_path.write_text(prefix + f'#include "{base}"\n#include "{power_path}"\n' + inc + settings)

    profile = f'usb2-display-{variant}'
    profile_path = linux / board / f'{name}-{profile}.dts'
    profile_path.write_text(prefix + f'#include "{usb.name}"\n' + inc + settings)
    profiles.append(profile)

    with_touch = linux / board / f'{name}-{profile}-touch.dts'
    with_touch.write_text(prefix + f'#include "{profile_path.name}"\n#include "{touch.name}"\n\n'
                          f'&touchscreen {{\n\tfirmware-name = "{firmware}";\n}};\n')
    profiles.append(f'{profile}-touch')

new_lines = ''.join(f'dtb-$(CONFIG_ARCH_QCOM)\t+= {name}-{profile}.dtb\n' for profile in profiles)
makefile.write_text(contents.replace(anchor, anchor + new_lines, 1))
