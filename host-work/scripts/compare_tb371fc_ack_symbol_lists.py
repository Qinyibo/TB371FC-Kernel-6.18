from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import runpy


work = Path(__file__).parent
with redirect_stdout(io.StringIO()):
    inventory = runpy.run_path(str(work / 'inspect_tb371fc_module_abi.py'))
module_users = inventory['users']
original_symbols = set(module_users)
assert len(original_symbols) == 429 and len(inventory['modules']) == 8

root = work / 'ack-symbol-audit'
verified = json.loads((root / 'verified-lists.json').read_text(encoding='utf-8-sig'))


def read_symbols(path):
    output = set()
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.split('#', 1)[0].strip()
        if re.fullmatch(r'\[[A-Za-z0-9_]+\]', line) or not line:
            continue
        if not re.fullmatch(r'[A-Za-z0-9_.$]+', line):
            raise ValueError(f'Unexpected KMI list entry in {path.name}: {line!r}')
        output.add(line)
    return output


out = {}
for branch in ('android16-6.12', 'android17-6.18'):
    verified_names = {entry['file'] for entry in verified if entry['branch'] == branch}
    all_names = set((root / branch / 'selected-files.txt').read_text(encoding='utf-8-sig').splitlines())
    assert verified_names == all_names
    listed = set()
    for file in sorted(all_names):
        listed.update(read_symbols(root / branch / Path(file).name))
    present = original_symbols & listed
    absent = original_symbols - listed
    out[branch] = {'list_files': len(all_names), 'unique_listed': len(listed), 'total_legacy': len(original_symbols),
                   'listed_legacy': len(present), 'unlisted_legacy': len(absent),
                   'unlisted_examples': sorted(s for s in absent if s.startswith(('msm_', 'mpq_', 'qsee', 'qtee_', 'subsys_')))[:20],
                   'by_module': {name: {'total': info['import_count'], 'listed': sum(name in module_users[s] for s in present)}
                                 for name, info in inventory['modules'].items()}}
print(json.dumps(out, indent=2, sort_keys=True))
