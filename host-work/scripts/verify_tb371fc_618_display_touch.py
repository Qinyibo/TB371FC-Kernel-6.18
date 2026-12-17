from pathlib import Path
import re
import sys


root = Path(sys.argv[1])
profiles = sorted(root.glob('sm8250-lenovo-tb371fc-usb2-display-*.dtb.dts'))
assert len(profiles) == 4, profiles


def node(data, name):
    match = re.search(r'^([\t]+)' + re.escape(name) + r' \{\n(.*?)^\1\};$',
                      data, re.MULTILINE | re.DOTALL)
    assert match is not None, name
    return match.group(2)


for path in profiles:
    data = path.read_text()
    variant = 'tianma' if 'tianma' in path.name else 'boe'
    backlight = node(data, 'backlight@11')
    panel = node(data, 'panel@0')
    settings = {'tianma': ('0xdb', 'novatek_ts_tm_fw_6.bin'),
                'boe': ('0xda', 'novatek_ts_fw_boe_6.bin')}
    bias_config, firmware = settings[variant]
    assert f'lenovo,backlight-config = <{bias_config}>;' in backlight
    assert f'lenovo,tb371fc-{variant}-nt36532' in panel
    assert data.count('regulator-name = "vreg_s5a";') == 1
    assert data.count('qcom,dual-dsi-mode;') == 2
    assert data.count('qcom,sync-dual-dsi;') == 2
    assert data.count('qcom,master-dsi;') == 1
    assert 'status = "okay";' in node(data, 'usb@a6f8800')
    assert 'dr_mode = "peripheral";' in node(data, 'usb@a600000')
    assert 'status = "disabled";' in node(data, 'ufshc@1d84000')
    if '-touch.' in path.name:
        touch = node(data, 'touchscreen@0')
        assert f'firmware-name = "{firmware}";' in touch
        assert 'spi-max-frequency = <0x927c00>;' in touch
        assert re.search(r'reset-gpios = <0x[\da-f]+ 0x38 0x01>;', touch)
        assert re.search(r'irq-gpios = <0x[\da-f]+ 0x44 0x00>;', touch)
    else:
        assert 'touchscreen@0' not in data
    print(f'PASS {path.name}: dual DSI, panel/backlight variant, shared S5A, USB2 and isolated touch status')
