#!/usr/bin/env bash
# 自检当前 WSL2 环境是否对齐 TB371FC 主机基线（不修改任何文件）
# 用法: bash env/check-env.sh [可选: 离线纯固件目录路径]
set -euo pipefail

FW_DIR="${1:-}"
PASS=0
WARN=0
FAIL=0

ok()   { printf '[OK]   %s\n' "$1"; PASS=$((PASS+1)); }
warn() { printf '[WARN] %s\n' "$1"; WARN=$((WARN+1)); }
fail() { printf '[FAIL] %s\n' "$1"; FAIL=$((FAIL+1)); }

echo "=== 1. OS 与文件系统检查 ==="
if [[ -f /etc/os-release ]]; then
  . /etc/os-release
  if [[ "${ID:-}" == "ubuntu" && "${VERSION_ID:-}" == "24.04" ]]; then
    ok "OS: ${PRETTY_NAME}"
  else
    warn "OS: ${PRETTY_NAME:-unknown} (主机基线为 Ubuntu 24.04 LTS)"
  fi
fi

fs_type="$(df -T . | awk 'NR==2 {print $2}')"
avail_gb="$(df -BG . | awk 'NR==2 {gsub(/G/,"",$4); print $4}')"
if [[ "$PWD" == /mnt/* || "$fs_type" == "9p" || "$fs_type" == "drvfs" ]]; then
  warn "当前工作目录位于 $PWD ($fs_type)。编译 Linux 6.18 / AOSP 16 请务必切换到 WSL 原生 ext4 目录！"
else
  ok "工作目录文件系统: $fs_type，可用空间: ${avail_gb}G"
fi

mem_gb="$(free -g | awk '/^Mem:/ {print $2}')"
swap_gb="$(free -g | awk '/^Swap:/ {print $2}')"
if (( mem_gb >= 44 )); then
  ok "内存 ${mem_gb}G + Swap ${swap_gb}G（满足 AOSP 16 全编与内核构建）"
elif (( mem_gb >= 20 )); then
  ok "内存 ${mem_gb}G + Swap ${swap_gb}G（满足 Linux 6.18 / 4.19 内核构建；全编 AOSP 16 建议在 .wslconfig 上调至 48G+16G）"
else
  warn "内存仅 ${mem_gb}G + Swap ${swap_gb}G，大型链接可能 OOM，请参考 env/wslconfig.example 调整"
fi

echo
echo "=== 2. 核心工具链检查 ==="
check_cmd() {
  local c="$1" pat="${2:-}"
  if ! command -v "$c" >/dev/null 2>&1; then
    fail "缺少命令: $c"
    return
  fi
  local line
  line="$("$c" --version 2>&1 | head -n 1 || true)"
  if [[ -n "$pat" ]] && ! printf '%s' "$line" | grep -Eq "$pat"; then
    warn "$c 版本与主机基线不同: $line (期望匹配: $pat)"
  else
    ok "$c -> $line"
  fi
}

check_cmd clang-21 '21\.1\.8'
check_cmd aarch64-linux-gnu-ld '2\.42'
check_cmd aarch64-linux-gnu-as '2\.42'
check_cmd gcc ''
check_cmd python3 '3\.12'
check_cmd java ''
check_cmd bc ''
check_cmd bison ''
check_cmd flex ''
check_cmd zstd ''
check_cmd git ''
check_cmd make ''

for opt in dtc mkfs.erofs fsck.erofs mkfs.f2fs simg2img img2simg; do
  if command -v "$opt" >/dev/null 2>&1; then
    ok "附加/镜像工具: $opt ($("$opt" --version 2>&1 | head -n 1 || true))"
  else
    warn "未在 PATH 找到可选工具: $opt（完整安装可运行 sudo bash env/setup-wsl-env.sh）"
  fi
done

echo
echo "=== 3. AOSP 16 / Mesa 扩展工具（非纯内核必需）==="
for ext in repo git-lfs ninja cmake meson; do
  if command -v "$ext" >/dev/null 2>&1; then
    ok "AOSP/Mesa 工具: $ext"
  else
    warn "未安装 $ext（跑原生 Android 16 全编译前用 --with-aosp 或手动安装）"
  fi
done

if [[ -n "$FW_DIR" ]]; then
  echo
  echo "=== 4. 离线原厂固件核验 ($FW_DIR) ==="
  tfa="$FW_DIR/tfa98xx_QS.cnt"
  if [[ -f "$tfa" ]]; then
    sz="$(wc -c < "$tfa")"
    sha="$(sha256sum "$tfa" | awk '{print $1}')"
    if [[ "$sz" -eq 26245 && "$sha" == a3f64160* ]]; then
      ok "tfa98xx_QS.cnt 校验通过 (26245 B, sha256=$sha)"
    else
      warn "tfa98xx_QS.cnt 存在但规格异常 (size=$sz, sha256=$sha；期望 26245 B, a3f64160...)"
    fi
  else
    warn "未找到 $tfa"
  fi
fi

echo
printf '汇总: PASS=%d, WARN=%d, FAIL=%d\n' "$PASS" "$WARN" "$FAIL"
if (( FAIL > 0 )); then
  exit 1
fi
