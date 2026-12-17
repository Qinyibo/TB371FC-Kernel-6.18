import hashlib
import json
from pathlib import Path
import runpy
import subprocess


work = Path(__file__).parent
ref = Path('/mnt/d/TB371FC-release/tb371fc-last-20261116')
tools = Path('/var/tmp/tb371fc-evolution-6.18.64/out/scripts/dtc')
dest = work / 'tb371fc-stock-trees'
dest.mkdir(exist_ok=True)
parts = runpy.run_path(str(work / 'inspect_tb371fc_dtb.py'))['parts']
base = list(parts(ref / 'boot.img'))[0][1]
overlays = list(parts(ref / 'dtbo.img'))
files = {'kona-v2.1.dtb': base}
for index in (2, 7):
    files[f'overlay-{index}.dtb'] = overlays[index][1]

for name, blob in files.items():
    path = dest / name
    path.write_bytes(blob)
    assert path.stat().st_size == len(blob)
    with path.with_suffix('.dts').open('wb') as out:
        subprocess.run([tools / 'dtc', '-q', '-q', '-q', '-I', 'dtb', '-O', 'dts', path], stdout=out, check=True)

for index in (2, 7):
    output = dest / f'combined-{index}.dtb'
    result = subprocess.run([tools / 'fdtoverlay', '-i', 'kona-v2.1.dtb', '-o', output.name, f'overlay-{index}.dtb'],
                            cwd=dest, capture_output=True, text=True)
    record = {'overlay': index, 'rc': result.returncode, 'diagnostic': result.stderr.strip()}
    if result.returncode == 0:
        with output.with_suffix('.dts').open('wb') as out:
            subprocess.run([tools / 'dtc', '-q', '-q', '-q', '-I', 'dtb', '-O', 'dts', output], stdout=out, check=True)
        record['sha256'] = hashlib.sha256(output.read_bytes()).hexdigest()
    print(json.dumps(record))
