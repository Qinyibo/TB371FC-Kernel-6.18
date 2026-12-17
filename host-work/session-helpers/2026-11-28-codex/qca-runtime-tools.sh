set -euo pipefail
root=/var/tmp/tb371fc-adreno-20261128-ubuntu
apt_dir=$root/mesa/apt
mkdir -p "$root/wlan-debs" "$root/wlan-tools"
cd "$root/wlan-debs"
apt-get -o APT::Architecture=arm64 -o APT::Architectures=arm64 \
    -o "Dir::Etc::SourceList=$apt_dir/ports.sources" -o Dir::Etc::SourceParts=- \
    -o "Dir::State::lists=$apt_dir/lists" download iw:arm64 libnl-3-200:arm64 libnl-genl-3-200:arm64 wireless-regdb
sha256sum -- *.deb > ../wlan-tools.sha256
for package in *.deb; do
    dpkg-deb -x "$package" ../wlan-tools
done
