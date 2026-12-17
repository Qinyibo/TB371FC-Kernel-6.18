from pathlib import Path
import runpy
import sys


helpers = runpy.run_path(str(Path(__file__).with_name('audit_tb371fc_storage_fdt.py')))
cells, strings = helpers['cells'], helpers['string_list']
tree = helpers['load_tree'](Path(sys.argv[1]))
phandles = {cells(props['phandle'])[0]: path for path, props in tree.items() if 'phandle' in props}


def node(suffix):
    path, = [path for path in tree if path.endswith('/' + suffix)]
    return tree[path]


def rail(source, key, pmic, name, minimum, maximum):
    ref, = cells(source[key])
    path = phandles[ref]
    assert path.rsplit('/', 1)[1] == name, (key, path)
    assert strings(tree[path.rsplit('/', 1)[0]]['qcom,pmic-id']) == [pmic], (key, path)
    assert cells(tree[path]['regulator-min-microvolt']) == [minimum], (key, path)
    assert cells(tree[path]['regulator-max-microvolt']) == [maximum], (key, path)
    return tree[path.rsplit('/', 1)[0]]


host = node('ufshc@1d84000')
phy = node('phy@1d87000')
assert strings(host['status']) == strings(phy['status']) == ['disabled']
assert strings(tree['']['compatible']) == ['lenovo,tb371fc', 'qcom,sm8250']
assert strings(tree['/aliases']['serial0'])[0].endswith('/serial@988000')
assert cells(host['lanes-per-direction']) == [2]
gpio, pin, flags = cells(host['reset-gpios'])
assert pin == 180 and flags == 1 and 'qcom,sm8250-pinctrl' in strings(tree[phandles[gpio]]['compatible'])
parent_a = rail(host, 'vcc-supply', 'a', 'ldo17', 2496000, 3008000)
rail(host, 'vccq-supply', 'a', 'ldo6', 1200000, 1200000)
rail(host, 'vccq2-supply', 'a', 'smps4', 1800000, 1920000)
rail(phy, 'vdda-phy-supply', 'a', 'ldo5', 880000, 880000)
rail(phy, 'vdda-pll-supply', 'a', 'ldo9', 1200000, 1200000)
rail(parent_a, 'vdd-l3-l4-l5-l18-supply', 'a', 'smps6', 950000, 1128000)
rail(parent_a, 'vdd-l6-l9-supply', 'c', 'smps8', 1350000, 1400000)
rail(parent_a, 'vdd-l13-l16-l17-supply', 'c', 'bob', 3008000, 3960000)
for key in ('vcc-max-microamp', 'vccq-max-microamp', 'vccq2-max-microamp'):
    assert cells(host[key]) == [800000], key
print('PASS: inherited UART, UFS rails and their upstream parents, GPIO reset and disabled status')
