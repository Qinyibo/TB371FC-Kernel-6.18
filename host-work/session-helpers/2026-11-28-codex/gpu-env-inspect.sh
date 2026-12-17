set -euo pipefail
base=/var/tmp/tb371fc-tianma-20261128-codex/m2-tianma-r2
src=$base/source
qcom=$src/arch/arm64/boot/dts/qcom
grep -nE 'gmu:|gpu:|gpu_mem:|adreno-smmu' "$qcom/sm8250.dtsi"
grep -nE 'headless|render.*node|of_match|gpu-only' "$src/drivers/gpu/drm/msm/msm_drv.c"
ls -l /var/tmp/tb371fc-render-headers.*/root/usr/include
find /var/tmp/tb371fc-render-arm64.*/cross -maxdepth 4 -name '*ld*'
for tool in curl pkgconf pkg-config bison flex ccache c++ aarch64-linux-gnu-gcc qemu-aarch64-static meson ninja pip3; do
    command -v "$tool" || true
done
sudo -n true && echo sudo-available
apt-cache policy gcc-aarch64-linux-gnu meson ninja-build python3-mako bison flex
curl -fsSL -o /dev/null --max-time 12 https://archive.mesa3d.org/mesa-25.2.8.tar.xz && echo mesa-archive-reachable
curl -fsSL -o /dev/null --max-time 12 https://ports.ubuntu.com/ubuntu-ports/dists/noble/InRelease && echo ubuntu-ports-reachable
