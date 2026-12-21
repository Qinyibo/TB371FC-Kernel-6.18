#!/bin/bash
set -euo pipefail
test "$(id -u)" = 1000
cd /work
host=out/soong/.intermediates/external/mesa3d/src/compiler/isaspec/encode_py_binary/linux_glibc_x86_64/encode_py_binary
gen=out/soong/.intermediates/external/mesa3d/src/freedreno/isa/encode.h/gen/src/freedreno/isa/encode.h
src=external/mesa3d/src/freedreno/isa/ir3.xml
d=$(mktemp -d /tmp/r6-ir3.XXXXXX)
echo ROOT="$d"
sha256sum "$gen"
for n in 1 2 3;do
   "$host" --xml "$src" --out-h "$d/$n.h"
   sha256sum "$d/$n.h"
done
for n in 4 5;do
   PYTHONHASHSEED=0 "$host" --xml "$src" --out-h "$d/$n.h"
   sha256sum "$d/$n.h"
done
python3 - "$d" "$gen" <<'PY'
import sys,collections,pathlib
f=pathlib.Path(sys.argv[1])
a=pathlib.Path(sys.argv[2]).read_text().splitlines()
for file in sorted(f.glob('*.h')):
 b=file.read_text().splitlines()
 print(file.name,len(b),'different_positions', sum(u!=v for u,v in zip(a,b)), 'same_permutation',collections.Counter(a)==collections.Counter(b))
print([(a,b) for a,b in zip(a,b) if a!=b][:2])
PY
