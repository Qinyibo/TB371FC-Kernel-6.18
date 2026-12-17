set -euo pipefail
base=/var/tmp/tb371fc-adreno-20261128-ubuntu/mesa
mkdir -p "$base"
cd "$base"
curl --fail --location --retry 3 --max-time 420 -C - -o mesa-25.2.8.tar.xz https://archive.mesa3d.org/mesa-25.2.8.tar.xz
sha256sum mesa-25.2.8.tar.xz
tar -xf mesa-25.2.8.tar.xz
