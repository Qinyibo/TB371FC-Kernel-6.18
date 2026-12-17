import importlib.util
import sys
from pathlib import Path
import zipfile

project, output = map(Path, sys.argv[1:])
spec = importlib.util.spec_from_file_location('sdk_zip', project / 'scripts/los23/firststage/read-sdk-ramdisk.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class WindowedArchive(module.HTTPArchive):
    def read(self, size=-1):
        if size < 0 or size <= 8 * 1024**2:
            return super().read(size)
        parts = []
        while size > 0:
            chunk = super().read(min(size, 8 * 1024**2))
            if not chunk:
                break
            size -= len(chunk)
            parts.append(chunk)
        return b''.join(parts)

with zipfile.ZipFile(WindowedArchive()) as archive:
    entry = archive.getinfo('arm64-v8a/vendor.img')
    print(f'{entry.filename}: compressed={entry.compress_size:,} raw={entry.file_size:,}', flush=True)
    with archive.open(entry) as data, output.open('wb') as target:
        for chunk in iter(lambda: data.read(2 * 1024**2), b''):
            target.write(chunk)
