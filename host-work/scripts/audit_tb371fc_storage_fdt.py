import json
from pathlib import Path
import struct


root = Path(__file__).parent / 'tb371fc-stock-trees'


def load_tree(path):
    data = path.read_bytes()
    magic, total, begin, strings, _, _, _, _, string_size, structure_size = struct.unpack_from('>10I', data)
    if magic != 0xd00dfeed or total > len(data) or begin + structure_size > total or strings + string_size > total:
        raise ValueError('Bad FDT header')
    nodes = {}
    stack = []
    offset = begin
    while offset < begin + structure_size:
        token = struct.unpack_from('>I', data, offset)[0]
        offset += 4
        if token == 1:
            end = data.index(0, offset)
            stack.append(data[offset:end].decode())
            nodes['/'.join(stack)] = {}
            offset = (end + 4) & ~3
        elif token == 2:
            stack.pop()
        elif token == 3:
            size, name_start = struct.unpack_from('>2I', data, offset)
            offset += 8
            name = data[strings + name_start:data.index(0, strings + name_start)].decode()
            nodes['/'.join(stack)][name] = data[offset:offset + size]
            offset = (offset + size + 3) & ~3
        elif token == 9:
            break
        elif token != 4:
            raise ValueError(f'Invalid FDT token {token}')
    return nodes


def cells(blob):
    return [number for number, in struct.iter_unpack('>I', blob)]


def string_list(blob):
    return [v.decode() for v in blob.rstrip(b'\0').split(b'\0')]


def inspect(tree_path):
    tree = load_tree(tree_path)
    handles = {cells(props['phandle'])[0]: path for path, props in tree.items() if 'phandle' in props}
    ufs_host = tree['/soc/ufshc@1d84000']
    ufs_phy = tree['/soc/ufsphy_mem@1d87000']
    sd = tree['/soc/sdhci@8804000']
    uart = tree['/soc/qcom,qup_uart@988000']

    def rails(section, names):
        output = {}
        for supply in names:
            path = handles[cells(section[supply])[0]]
            props = tree[path]
            output[supply] = {'rail': string_list(props['regulator-name'])[0],
                              **{key: cells(props[key])[0] for key in ('regulator-min-microvolt',
                                 'regulator-max-microvolt', 'qcom,init-voltage') if key in props}}
        return output

    def gpio(section, name):
        handle, pin, flags = cells(section[name])
        return {'provider': handles[handle], 'pin': pin, 'flags': flags}

    def pins(section, name):
        ret = []
        for handle in cells(section[name]):
            pin_node = handles[handle]
            ret.append({'node': pin_node.rsplit('/', 1)[1], 'pins': sorted({label for path, props in tree.items()
                         if (path == pin_node or path.startswith(pin_node + '/')) and 'pins' in props
                         for label in string_list(props['pins'])})})
        return ret

    return {
        'ufs': {
            'host': rails(ufs_host, ('vcc-supply', 'vccq-supply', 'vccq2-supply', 'vdd-hba-supply',
                                    'qcom,vccq-parent-supply', 'qcom,vddp-ref-clk-supply')),
            'phy': rails(ufs_phy, ('vdda-phy-supply', 'vdda-pll-supply')),
            'host_currents': {key: cells(value)[0] for key, value in ufs_host.items()
                              if key in ('vcc-max-microamp', 'vccq-max-microamp', 'vccq2-max-microamp')},
            'pin_reset_states': pins(ufs_host, 'pinctrl-0') + pins(ufs_host, 'pinctrl-1'),
         },
        'sd': {'rails': rails(sd, ('vdd-supply', 'vdd-io-supply')), 'cd_gpio': gpio(sd, 'cd-gpios'),
               'pwr_gpio': gpio(sd, 'pwr-gpios'), 'active_pins': pins(sd, 'pinctrl-0'),
               'bus_width': cells(sd['qcom,bus-width'])[0], 'vdd_uV': cells(sd['qcom,vdd-voltage-level']),
               'vqmmc_uV': cells(sd['qcom,vdd-io-voltage-level'])},
        'uart': {'path': string_list(tree['/aliases']['serial0'])[0], 'active_pins': pins(uart, 'pinctrl-0')},
    }


if __name__ == '__main__':
    report = inspect(root / 'combined-2.dtb')
    if report != inspect(root / 'combined-7.dtb'):
        raise ValueError('Selected overlays disagree on observed storage and UART properties')
    print(json.dumps(report, indent=2, sort_keys=True))
