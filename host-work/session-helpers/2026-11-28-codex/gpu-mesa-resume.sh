set -euo pipefail
cd /var/tmp/tb371fc-adreno-20261128-ubuntu/mesa
if [[ ! -f meson-1.7.2/mesonbuild/mesonmain.py ]]; then
    curl -fsSL --retry 2 -o meson-1.7.2.json https://pypi.org/pypi/meson/1.7.2/json
    python3 - <<'PY'
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

data = json.loads(Path("meson-1.7.2.json").read_text())
wheel = next(item for item in data["urls"] if item["filename"].endswith(".whl"))
path = Path(wheel["filename"])
subprocess.run(["curl", "-fsSL", "--retry", "2", "-o", str(path), wheel["url"]], check=True)
assert hashlib.sha256(path.read_bytes()).hexdigest() == wheel["digests"]["sha256"]
with ZipFile(path) as archive:
    archive.extractall("meson-1.7.2")
PY
fi
export PYTHONPATH=$PWD/meson-1.7.2
meson=(python3 -m mesonbuild.mesonmain)
"${meson[@]}" setup build-freedreno mesa-25.2.8 --cross-file arm64.ini --prefix /usr --libdir lib \
  --wrap-mode=nofallback -Dxmlconfig=disabled -Dfreedreno-kmds=msm \
  --buildtype release --strip -Dplatforms= -Dgallium-drivers=freedreno -Dvulkan-drivers= \
  -Dglx=disabled -Degl=enabled -Dgbm=enabled -Dgles1=disabled -Dgles2=enabled \
  -Dllvm=disabled -Dglvnd=disabled -Dvideo-codecs= \
  -Dgallium-va=disabled \
  -Dlibunwind=disabled -Dlmsensors=disabled -Dbuild-tests=false
"${meson[@]}" compile -C build-freedreno -j 12
DESTDIR="$PWD/installed" "${meson[@]}" install -C build-freedreno --no-rebuild
