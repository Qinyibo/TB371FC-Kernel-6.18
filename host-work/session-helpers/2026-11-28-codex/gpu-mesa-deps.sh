set -euo pipefail
base=/var/tmp/tb371fc-adreno-20261128-ubuntu/mesa
mkdir -p "$base"/{debs,sysroot,apt/lists/partial,apt/archives/partial}
cd "$base"
cat > apt/ports.sources <<'EOF'
Types: deb
URIs: https://ports.ubuntu.com/ubuntu-ports
Suites: noble noble-updates noble-security
Components: main
Architectures: arm64
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
opts=(-o APT::Architecture=arm64 -o APT::Architectures=arm64
      -o "Dir::Etc::SourceList=$base/apt/ports.sources"
      -o Dir::Etc::SourceParts=- -o "Dir::State::lists=$base/apt/lists"
      -o "Dir::Cache::archives=$base/apt/archives")
apt-get "${opts[@]}" update
cd debs
apt-get "${opts[@]}" download libdrm-dev:arm64 libdrm2:arm64 libdrm-freedreno1:arm64 \
    libexpat1-dev:arm64 libexpat1:arm64 zlib1g-dev:arm64 zlib1g:arm64 libpciaccess0:arm64 \
    libzstd-dev:arm64 libzstd1:arm64 libatomic1:arm64 libgcc-s1:arm64
sha256sum -- *.deb > ../deps.sha256
for package in *.deb; do
    dpkg-deb -x "$package" ../sysroot
done
