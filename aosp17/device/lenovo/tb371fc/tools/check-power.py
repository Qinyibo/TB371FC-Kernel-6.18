"""Check powerhint against the DTB the board actually consumes."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
config = json.loads((root / 'power/powerhint.json').read_text())
rc = (root / 'power/power.tb371fc.rc').read_text()
labels = (root / 'sepolicy/vendor/genfs_contexts').read_text()
nodes = {node['Name']: node for node in config['Nodes']}
assert len(nodes) == len(config['Nodes']) == 4
for name, node in nodes.items():
    assert name.endswith('Min') and node['Path'].endswith('min_freq')
    key = name[:-3]
    gpu = key == 'Gpu'
    table = '/soc@0/gpu@3d00000/opp-table' if gpu else '/opp-table-cpu' + key[-1]
    opp = subprocess.check_output(['fdtget', '-l', sys.argv[1], table], text=True)
    rates = {int(x[4:]) // (1 if gpu else 1000) for x in opp.split() if x.startswith('opp-')}
    values = list(map(int, node['Values']))
    assert values[node['DefaultIndex']] == 0
    assert all(x in rates for x in values[:-1]), (name, rates, values)
    assert 'chown system system ' + node['Path'] in rc
    assert node['Path'].removeprefix('/sys/class').removeprefix('/sys') + ' ' in labels
hints = {}
for a in config['Actions']:
    h = hints.setdefault(a['PowerHint'], {})
    assert a['Node'] not in h
    assert a['Value'] in nodes[a['Node']]['Values'][:-1]
    h[a['Node']] = a['Value']
durations = {'INTERACTION': 80, 'DISPLAY_UPDATE_IMMINENT': 14, 'LAUNCH': 600, 'ADPF_CPU': 14}
assert set(hints) == set(durations)
assert all(a['Duration'] == durations[a['PowerHint']] for a in config['Actions'])
assert 'max_freq' not in rc
assert set(hints['LAUNCH']) == set(nodes)
assert hints['ADPF_CPU'] == {'Cpu4Min': '1171200'}, hints['ADPF_CPU']
for hint in ('INTERACTION', 'DISPLAY_UPDATE_IMMINENT'):
    assert set(hints[hint]) == {'Cpu4Min', 'GpuMin'}
print(len(nodes), 'nodes,', len(hints), 'hints,', len(config['Actions']), 'votes')
