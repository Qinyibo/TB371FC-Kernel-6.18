#!/usr/bin/env bash
# 一键配齐 TB371FC 在 Ubuntu 24.04 (Noble) WSL2 下与主机对齐的开发环境
# 用法:
#   sudo bash env/setup-wsl-env.sh              # 仅内核 6.18 / 4.19 + 镜像工具
#   sudo bash env/setup-wsl-env.sh --with-aosp  # 额外安装 AOSP 16 + Mesa/开源HAL 依赖
set -euo pipefail

WITH_AOSP=0
for arg in "$@"; do
  case "$arg" in
    --with-aosp) WITH_AOSP=1 ;;
    -h|--help)
      echo "Usage: sudo bash $0 [--with-aosp]"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  echo "ERROR: 请使用 sudo 运行本脚本: sudo bash $0 $*" >&2
  exit 1
fi

if [[ -f /etc/os-release ]]; then
  . /etc/os-release
  if [[ "${ID:-}" != "ubuntu" || "${VERSION_ID:-}" != "24.04" ]]; then
    echo "WARNING: 当前发行版为 ${PRETTY_NAME:-unknown}，主机基线为 Ubuntu 24.04 LTS (Noble)；apt.llvm.org 默认按 noble 配置。" >&2
  fi
fi

export DEBIAN_FRONTEND=noninteractive

echo "[1/4] 更新基础索引并安装 APT 密钥依赖..."
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates curl gnupg wget lsb-release apt-transport-https

echo "[2/4] 配置 LLVM 21 官方源 (http://apt.llvm.org/noble/ llvm-toolchain-noble-21 main)..."
install -d -m 0755 /usr/share/keyrings /etc/apt/sources.list.d
if [[ ! -s /usr/share/keyrings/llvm-snapshot.gpg ]]; then
  curl -fsSL https://apt.llvm.org/llvm-snapshot.gpg.key | gpg --dearmor -o /usr/share/keyrings/llvm-snapshot.gpg
  chmod 0644 /usr/share/keyrings/llvm-snapshot.gpg
fi

cat > /etc/apt/sources.list.d/llvm21.list <<'EOF'
deb [signed-by=/usr/share/keyrings/llvm-snapshot.gpg] http://apt.llvm.org/noble/ llvm-toolchain-noble-21 main
EOF

apt-get update

echo "[3/4] 安装内核 6.18 / R108 4.19 编译与镜像工具链..."
CORE_PKGS=(
  build-essential
  bc
  bison
  flex
  make
  git
  python3
  python3-pip
  cpio
  erofs-utils
  f2fs-tools
  libelf-dev
  libssl-dev
  libncurses-dev
  zstd
  lz4
  device-tree-compiler
  binutils-aarch64-linux-gnu
  gcc-aarch64-linux-gnu
  clang-21
  llvm-21
  lld-21
  openjdk-17-jre-headless
  android-sdk-libsparse-utils
  rsync
  ccache
  unzip
  pkg-config
  xz-utils
  file
)
apt-get install -y "${CORE_PKGS[@]}"

if [[ "$WITH_AOSP" -eq 1 ]]; then
  echo "[4/4] 安装原生 Android 16 (AOSP) + Mesa / drm_hwcomposer / minigbm 附加依赖..."
  AOSP_PKGS=(
    git-lfs
    ninja-build
    cmake
    meson
    python3-mako
    python3-yaml
    xmlstarlet
    zip
    fontconfig
    x11proto-core-dev
    libgl1-mesa-dev
    libx11-dev
    xsltproc
  )
  apt-get install -y "${AOSP_PKGS[@]}"
  git lfs install --system >/dev/null 2>&1 || true
else
  echo "[4/4] 跳过 --with-aosp 扩展包（后续全编 Android 16 时可随时补装）"
fi

echo
echo "=== 安装完成：关键工具版本校验 ==="
for cmd in clang-21 llvm-ar-21 ld.lld-21 aarch64-linux-gnu-ld aarch64-linux-gnu-as gcc python3 java dtc zstd make; do
  if command -v "$cmd" >/dev/null 2>&1; then
    printf '  %-24s -> %s\n' "$cmd" "$("$cmd" --version 2>&1 | head -n 1)"
  else
    printf '  %-24s -> MISSING\n' "$cmd"
  fi
done
echo
echo "提示：编译 R108 4.19 严格复现或把 clang-21 作为默认 clang 时，在当前 shell 导出："
echo "  export PATH=/usr/lib/llvm-21/bin:\$PATH"
