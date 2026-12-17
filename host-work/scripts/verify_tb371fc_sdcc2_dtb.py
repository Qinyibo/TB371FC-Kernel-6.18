from pathlib import Path
import runpy
import sys


functions = runpy.run_path(str(Path(__file__).with_name('audit_tb371fc_storage_fdt.py')))
cells, strings = functions['cells'], functions['string_list']
tree = functions['load_tree'](Path(sys.argv[1]))
handles = {cells(props['phandle'])[0]: name for name, props in tree.items() if 'phandle' in props}
host_path, = [name for name in tree if name.endswith('/mmc@8804000')]
host = tree[host_path]

assert strings(host['status']) == ['disabled']
assert cells(host['bus-width']) == [4]
assert strings(host['pinctrl-names']) == ['default', 'sleep']

for property_name, expected_pin in {'cd-gpios': 14, 'redriver-power-gpios': 75}.items():
    controller, gpio, flags = cells(host[property_name])
    assert (gpio, flags) == (expected_pin, 0)
    assert 'qcom,sm8250-pinctrl' in strings(tree[handles[controller]]['compatible'])

for supply, node_name, minimum in (('vmmc-supply', 'ldo9', 2704000), ('vqmmc-supply', 'ldo6', 1800000)):
    regulator, = cells(host[supply])
    path = handles[regulator]
    parent, actual_name = path.rsplit('/', 1)
    assert actual_name == node_name and strings(tree[parent]['qcom,pmic-id']) == ['c']
    assert cells(tree[path]['regulator-min-microvolt']) == [minimum]
    assert cells(tree[path]['regulator-max-microvolt']) == [2960000]

for name, drive in (('pinctrl-0', 16), ('pinctrl-1', 2)):
    state, cd = (handles[h] for h in cells(host[name]))
    assert cells(tree[state + '/clk-pins']['drive-strength']) == [drive]
    assert cells(tree[state + '/cmd-data-pins']['drive-strength']) == [drive]
    assert strings(tree[cd]['pins']) == ['gpio14']
print('PASS: SDCC2 active-high card detect and redriver, C-L9/L6 supplies, pin states and disabled status')
