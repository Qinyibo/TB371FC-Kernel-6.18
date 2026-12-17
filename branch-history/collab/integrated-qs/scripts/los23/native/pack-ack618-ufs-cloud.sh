#!/usr/bin/env bash
# 方案 UFS 原生启动（普通 boot_a + dtbo_a + super(system_a+vendor_a) + 实体持久化 userdata）
# 同步合入全部实机验收硬件修复：
#   - 完整物理内存 + hi_bad_window no-map
#   - 原生 120Hz + 60Hz 双模式 (0007)
#   - 三颗实体按键 + SPMI 野中断清空 (0008)
#   - PM8150B 充电 + ADC5 7路遥测 + Type-C 检测
#   - QCA6390 Wi-Fi (ath11k_pci + michael_mic)
#   - QCA6390 蓝牙全栈 (0009 + vreg_l16a + btlinux AIDL HAL + 内置原厂固件)
#   - F2FS + 软件 FBE + metadata_encryption (ufs-fbe.config)
set -euo pipefail

WORK="/hy-tmp/ack-61865-planA"
OUT_DIR="$WORK/ufs-pack/run-$(date +%Y%m%d-%H%M%S)"
BASE_PAYLOAD="/hy-tmp/tb371fc-cloud-20261204/work/runs/resume-20261129.CJPjIV/device01-ncm-detach/payload"
SYSROOT="/hy-tmp/tb371fc-cloud-20261204/work/tool-cache/noble-arm64-r108/sysroot"
MKBOOTIMG="$WORK/tools/mkbootimg"
KERNEL_OUT="$WORK/out"
KERNEL_SRC="$(readlink -f "$KERNEL_OUT/source")"
GEN_INIT_CPIO="$KERNEL_OUT/usr/gen_init_cpio"
REPO="$WORK/repo"
WLAN_FW="$WORK/wlan-fw"
ADSP_FW="$WORK/adsp-fw"
ENABLE_ADSP="${ENABLE_ADSP:-1}"
LLVM_BIN="$WORK/toolchain/linux-x86/clang-r596125/bin"
VENDOR_TREE="$WORK/vendor-pack/tree"
export PATH="$LLVM_BIN:/usr/sbin:/sbin:$PATH"

mkdir -p "$OUT_DIR/work" "$OUT_DIR/transfer" "$OUT_DIR/wlan-mods" "$OUT_DIR/pm8150b-mods" "$OUT_DIR/adsp-mods"

echo "[1/6] 重新编译树外 qcom_pm8150b_charger.ko 匹配最新 Module.symvers"
if [ -d "$WORK/pm8150b-chg-mod" ]; then
    make -C "$KERNEL_SRC" O="$KERNEL_OUT" M="$WORK/pm8150b-chg-mod" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
fi

echo "[2/6] 编译上游普通启动 DTBO 覆盖层并生成 dtbo_a.img"
cat > "$OUT_DIR/work/tb371fc-r108-ordinary-boot.dtso" <<'DTSO'
/dts-v1/;
/plugin/;

/ {
	qcom,board-id = <0x0b 0x00>;
	compatible = "lenovo,tb371fc", "qcom,sm8250";
	model = "Qualcomm Technologies, Inc. kona QRD";

	fragment@0 {
		target = <&tb371fc_boot_chosen>;
		__overlay__ {
			tb371fc,dtbo-control = "entry-2";
		};
	};
};
DTSO

dtc -@ -I dts -O dtb -o "$OUT_DIR/work/ordinary-boot.dtbo" "$OUT_DIR/work/tb371fc-r108-ordinary-boot.dtso"

python3 - "$WORK/inputs/recovery-a-full-rollback.img" "$MKBOOTIMG" "$OUT_DIR/work/ordinary-boot.dtbo" "$OUT_DIR/transfer/dtbo_a.img" <<'PY'
import struct, subprocess, sys
from pathlib import Path

rollback = Path(sys.argv[1])
mkbootimg = Path(sys.argv[2])
dtbo_new = Path(sys.argv[3]).read_bytes()
out = Path(sys.argv[4])

unpack_dir = out.parent.parent / "work/stock-rb"
unpack_dir.mkdir(parents=True, exist_ok=True)
subprocess.run(
    ["python3", "-B", str(mkbootimg / "unpack_bootimg.py"), "--boot_img", str(rollback), "--out", str(unpack_dir)],
    check=True, stdout=subprocess.DEVNULL,
)
raw = bytearray((unpack_dir / "recovery_dtbo").read_bytes())
magic, total_sz, hdr_sz, ent_sz, cnt, ent_off, page_sz, ver = struct.unpack_from(">8I", raw, 0)
assert magic == 0xD7B7AB1E and cnt == 14
sz2, off2, id2, rev2, c0, c1, c2, c3 = struct.unpack_from(">8I", raw, ent_off + 2 * ent_sz)
assert len(dtbo_new) <= sz2
# Replace entry 2 payload in-place, zero-pad remainder, keep header & all other 13 entries intact
raw[off2:off2 + sz2] = dtbo_new + b"\x00" * (sz2 - len(dtbo_new))
struct.pack_into(">8I", raw, ent_off + 2 * ent_sz, len(dtbo_new), off2, id2, rev2, c0, c1, c2, c3)
out.write_bytes(raw)
print(f"Wrote {out}: {len(raw)} bytes (replaced entry[2] in 14-entry stock DTBO table, payload={len(dtbo_new)} bytes)")
PY

python3 "$REPO/scripts/inspect-dtbo.py" "$OUT_DIR/transfer/dtbo_a.img"

echo "[3/6] 准备 UFS 原生 board-ufs.dtb（导出 tb371fc_boot_chosen + 原生 UFS fstab）"
# 复用最新已验全功能 board.dtb（含全部硬件修复）
cp "$WORK/pack/latest/payload/board.dtb" "$OUT_DIR/work/board-ufs.dtb"
chmod u+w "$OUT_DIR/work/board-ufs.dtb"

# 导出 /chosen 的 phandle 和 /__symbols__/tb371fc_boot_chosen，并改为原生 UFS fstab
dtc -q -I dtb -O dts -o "$OUT_DIR/work/board-ufs.dts" "$OUT_DIR/work/board-ufs.dtb"
python3 - "$OUT_DIR/work/board-ufs.dts" "$OUT_DIR/work/board-ufs-patched.dts" <<'PY'
import re, sys
from pathlib import Path

dts = Path(sys.argv[1]).read_text()

# Find max existing phandle
phandles = [int(m, 16) for m in re.findall(r"phandle\s*=\s*<0x([0-9a-fA-F]+)>", dts)]
new_ph = (max(phandles) + 1) if phandles else 0x500

# Ensure /chosen has a phandle
m_chosen = re.search(r"(\n\tchosen\s*\{)(.*?)(\n\t\};)", dts, flags=re.S)
assert m_chosen, "Could not find /chosen node"
chosen_body = m_chosen.group(2)
if "phandle =" not in chosen_body:
    chosen_body = f"\n\t\tphandle = <0x{new_ph:x}>;" + chosen_body
    dts = dts[:m_chosen.start()] + m_chosen.group(1) + chosen_body + m_chosen.group(3) + dts[m_chosen.end():]
    print(f"Added phandle=0x{new_ph:x} to /chosen")

# Ensure /__symbols__ has tb371fc_boot_chosen = "/chosen";
if "__symbols__ {" in dts:
    if "tb371fc_boot_chosen" not in dts:
        dts = dts.replace("__symbols__ {", '__symbols__ {\n\t\ttb371fc_boot_chosen = "/chosen";', 1)
else:
    idx = dts.rfind("};")
    dts = dts[:idx] + '\n\t__symbols__ {\n\t\ttb371fc_boot_chosen = "/chosen";\n\t};\n};\n'

# Add stock always-on PM8150L rails (vreg_l1c 1.8V, vreg_l8c 1.8V, vreg_l10c 3.0-3.312V) without creating a regulators-0<->regulators-1 fw_devlink cycle
if 'regulator-name = "vreg_l10c"' not in dts:
    target_hdr = 'compatible = "qcom,pm8150l-rpmh-regulators";'
    idx = dts.find(target_hdr)
    if idx != -1:
        end_line = dts.find('\n', idx)
        reg1_block = dts[idx:idx+1500]
        m_vph = re.search(r'vdd-s8-supply = <0x([0-9a-f]+)>;', reg1_block)
        if m_vph and "vdd-l1-l8-supply" not in reg1_block:
            dts = dts[:end_line+1] + f'\t\t\t\tvdd-l1-l8-supply = <0x{m_vph.group(1)}>;\n' + dts[end_line+1:]
        bob_m = re.search(r'(\n\t\t\t\tbob\s*\{[^{}]*\};)', dts[idx:])
        if bob_m:
            insert_pos = idx + bob_m.end()
            extra_ldos = """

\t\t\t\tldo1 {
\t\t\t\t\tregulator-name = "vreg_l1c";
\t\t\t\t\tregulator-min-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-max-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-initial-mode = <0x03>;
\t\t\t\t\tregulator-always-on;
\t\t\t\t};

\t\t\t\tldo8 {
\t\t\t\t\tregulator-name = "vreg_l8c";
\t\t\t\t\tregulator-min-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-max-microvolt = <0x1b7740>;
\t\t\t\t\tregulator-initial-mode = <0x03>;
\t\t\t\t\tregulator-always-on;
\t\t\t\t};

\t\t\t\tldo10 {
\t\t\t\t\tregulator-name = "vreg_l10c";
\t\t\t\t\tregulator-min-microvolt = <0x2dc6c0>;
\t\t\t\t\tregulator-max-microvolt = <0x328980>;
\t\t\t\t\tregulator-initial-mode = <0x03>;
\t\t\t\t\tregulator-always-on;
\t\t\t\t};"""
            dts = dts[:insert_pos] + extra_ldos + dts[insert_pos:]
            print("Added stock always-on PM8150L vreg_l1c/vreg_l8c/vreg_l10c AFTER bob")

# Enable AP500U active stylus (novatek,pen-support + novatek,stylus-resol-double, matching stock DTBO fragment@70)
if 'novatek,pen-support;' not in dts and 'compatible = "novatek,NVT-ts-spi";' in dts:
    dts = dts.replace(
        'compatible = "novatek,NVT-ts-spi";',
        'compatible = "novatek,NVT-ts-spi";\n\t\t\t\t\tnovatek,pen-support;\n\t\t\t\t\tnovatek,stylus-resol-double;',
        1,
    )
    print("Enabled novatek,pen-support + novatek,stylus-resol-double on touchscreen@0")

Path(sys.argv[2]).write_text(dts)
PY

dtc -q -@ -I dts -O dtb -o "$OUT_DIR/work/board-ufs.dtb" "$OUT_DIR/work/board-ufs-patched.dts"

# 更新 /firmware/android/fstab 为原生 UFS（system ext4, vendor erofs, metadata ext4, misc emmc）
BASE=/firmware/android/fstab
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /firmware/android/vbmeta parts "vbmeta,vbmeta_system,boot"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" dev "system"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" type "ext4"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" mnt_flags "ro"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/system" fsmgr_flags "wait,slotselect,logical,first_stage_mount"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" dev "vendor"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" type "erofs"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" mnt_flags "ro"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/vendor" fsmgr_flags "wait,slotselect,logical,first_stage_mount"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" dev "/dev/block/by-name/metadata"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" type "ext4"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" mnt_flags "noatime,nosuid,nodev"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" fsmgr_flags "wait,first_stage_mount,formattable"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" dev "/dev/block/by-name/misc"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" type "emmc"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" mnt_flags "defaults"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" fsmgr_flags "defaults"

if [ "$ENABLE_ADSP" = "1" ] && [ -f "$ADSP_FW/qcom/sm8250/adsp.mdt" ]; then
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@17300000 status "okay"
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@17300000 firmware-name "qcom/sm8250/adsp.mdt"
    echo "DTB: enabled /soc@0/remoteproc@17300000 (firmware-name=qcom/sm8250/adsp.mdt)"
fi
if [ "$ENABLE_ADSP" = "1" ] && [ -f "$ADSP_FW/qcom/sm8250/slpi.mdt" ]; then
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@5c00000 status "okay"
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/remoteproc@5c00000 firmware-name "qcom/sm8250/slpi.mdt"
    echo "DTB: enabled /soc@0/remoteproc@5c00000 (firmware-name=qcom/sm8250/slpi.mdt)"
fi

# 启用 POGO 磁吸键盘 (qupv3_se13_i2c -> i2c@a94000, I2C-HID 0x60, IRQ GPIO 110 LEVEL_LOW)
TLMM_PH=$(fdtget -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/pinctrl@f100000 phandle)
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000 clock-frequency 1000000
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 compatible "hid-over-i2c"
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 reg 60
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 interrupt-parent "${TLMM_PH}"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 interrupts 110 8
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 reset-gpios "${TLMM_PH}" 72 1
fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 wake-gpios "${TLMM_PH}" 6c 0
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 hid-descr-addr 1
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 post-power-on-delay-ms 100
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a94000/keyboard@60 post-reset-deassert-delay-ms 120
echo "DTB: enabled POGO I2C-HID keyboard@60 on i2c@a94000 (tlmm=0x${TLMM_PH}, irq=110, rst=114, wake=108)"

# 离线 fdtoverlay 合并测试，验证 R108 叠加行为 100% 合法
# Opt-in, diagnostic-only: port the proven QS TDM pins without enabling
# amplifiers or selecting an Android audio route. This never flashes.
if [ "${QS_PINMUX_DIAG:-0}" = 1 ]; then
    qs_in="$OUT_DIR/work/board-ufs.dtb"
    qs_out="$OUT_DIR/work/board-ufs-qs-pinmux.dtb"
    qs_hash="$(sha256sum "$qs_in")"
    python3 "$REPO/scripts/los23/native/port-qs-diagnostic-pinmux.py" \
        "$qs_in" "$qs_out" --input-sha256 "${qs_hash%% *}"
    mv -- "$qs_out" "$qs_in"
fi

fdtoverlay -i "$OUT_DIR/work/board-ufs.dtb" -o "$OUT_DIR/work/merged-test.dtb" "$OUT_DIR/work/ordinary-boot.dtbo"
test "$(fdtget -ts "$OUT_DIR/work/merged-test.dtb" /chosen tb371fc,dtbo-control)" = "entry-2"
fdtget -ts "$OUT_DIR/work/merged-test.dtb" / compatible | grep -q "qcom,sm8250"
echo "DTB_OVERLAY_VERIFY_OK (entry-2 + qcom,sm8250)"

echo "[4/6] 收集全部硬件驱动模块并构建高速 UFS 原生 ramdisk-ufs.cpio.gz"
# 从现有 base initramfs 提取 Android 16 静态 /first_stage_init
mkdir -p "$OUT_DIR/work/base-root"
(cd "$OUT_DIR/work/base-root" && gzip -dc "$BASE_PAYLOAD/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames android-init first_stage_init system/bin/init 2>/dev/null || true)
FIRST_STAGE_INIT=""
for cand in "$OUT_DIR/work/base-root/android-init" "$OUT_DIR/work/base-root/first_stage_init" "$OUT_DIR/work/base-root/system/bin/init"; do
    if [ -f "$cand" ]; then
        FIRST_STAGE_INIT="$cand"
        break
    fi
done
if [ -z "$FIRST_STAGE_INIT" ]; then
    echo "Extracting all init candidates from base initramfs..."
    (cd "$OUT_DIR/work/base-root" && gzip -dc "$BASE_PAYLOAD/initramfs.cpio.gz" | cpio --quiet -it | grep -E "init$" | head -n 20)
    exit 1
fi
echo "FIRST_STAGE_INIT=$FIRST_STAGE_INIT"

# 拓扑收集 WLAN + BT + PM8150B 模块
python3 - "$KERNEL_OUT" "$OUT_DIR/wlan-mods" <<'PY'
import re, shutil, sys
from pathlib import Path

kout = Path(sys.argv[1])
dst = Path(sys.argv[2])
roots = [
    "drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.ko",
    "crypto/michael_mic.ko",
    "net/qrtr/qrtr-mhi.ko",
    "drivers/net/wireless/ath/ath11k/ath11k_pci.ko",
    "drivers/bluetooth/hci_uart.ko",
]
by_name = {p.name: p for p in kout.rglob("*.ko")}
visited, order = set(), []

def get_deps(p: Path):
    data = p.read_bytes()
    m = re.search(rb"\x00depends=([^\x00]*)\x00", data)
    if not m:
        return []
    return [x.strip() for x in m.group(1).decode("ascii", "ignore").split(",") if x.strip()]

def resolve(p: Path):
    if p.name in visited:
        return
    visited.add(p.name)
    for dep in get_deps(p):
        cand = by_name.get(f"{dep}.ko") or by_name.get(f"{dep.replace('_', '-')}.ko") or by_name.get(f"{dep.replace('-', '_')}.ko")
        if cand:
            resolve(cand)
    order.append(p)

for r in roots:
    resolve(kout / r)

with (dst / "modules.load").open("w") as f:
    for p in order:
        shutil.copy2(p, dst / p.name)
        f.write(p.name + "\n")
print("WLAN_BT_MODULES:", [p.name for p in order])
PY

python3 - "$KERNEL_OUT" "$WORK/pm8150b-chg-mod" "$OUT_DIR/pm8150b-mods" <<'PY'
import re, shutil, sys
from pathlib import Path

kout = Path(sys.argv[1])
chg_dir = Path(sys.argv[2])
dst = Path(sys.argv[3])
roots = [
    kout / "drivers/iio/adc/qcom-spmi-adc5.ko",
    kout / "drivers/regulator/qcom_usb_vbus-regulator.ko",
    kout / "drivers/power/supply/qcom_pm8150b_charger.ko",
    kout / "drivers/usb/typec/tcpm/qcom/qcom_pmic_tcpm.ko",
]
by_name = {p.name: p for p in kout.rglob("*.ko")}
visited, order = set(), []

def get_deps(p: Path):
    data = p.read_bytes()
    m = re.search(rb"\x00depends=([^\x00]*)\x00", data)
    if not m:
        return []
    return [x.strip() for x in m.group(1).decode("ascii", "ignore").split(",") if x.strip()]

def resolve(p: Path):
    if p.name in visited:
        return
    visited.add(p.name)
    for dep in get_deps(p):
        cand = by_name.get(f"{dep}.ko") or by_name.get(f"{dep.replace('_', '-')}.ko") or by_name.get(f"{dep.replace('-', '_')}.ko")
        if cand:
            resolve(cand)
    order.append(p)

for r in roots:
    if r.exists():
        resolve(r)

with (dst / "modules.load").open("w") as f:
    for p in order:
        shutil.copy2(p, dst / p.name)
        f.write(p.name + "\n")
print("PM8150B_MODULES:", [p.name for p in order])
PY

if [ "$ENABLE_ADSP" = "1" ] && [ -f "$ADSP_FW/qcom/sm8250/adsp.mdt" ]; then
python3 - "$KERNEL_OUT" "$OUT_DIR/adsp-mods" "$OUT_DIR/wlan-mods" "$OUT_DIR/pm8150b-mods" <<'PY'
import re, shutil, sys
from pathlib import Path

kout = Path(sys.argv[1])
dst = Path(sys.argv[2])
already = set()
for prev in sys.argv[3:]:
    for p in Path(prev).glob("*.ko"):
        already.add(p.name)

roots = [
    "drivers/hid/hid-multitouch.ko",
    "drivers/hid/i2c-hid/i2c-hid.ko",
    "drivers/hid/i2c-hid/i2c-hid-of.ko",
    "net/qrtr/qrtr-smd.ko",
    "drivers/misc/fastrpc.ko",
    "drivers/remoteproc/qcom_q6v5_pas.ko",
    "drivers/soc/qcom/pdr_interface.ko",
    "drivers/soc/qcom/apr.ko",
    "drivers/pinctrl/qcom/pinctrl-sm8250-lpi.ko",
    "sound/soc/qcom/qdsp6/q6core.ko",
    "sound/soc/qcom/qdsp6/q6afe.ko",
    "sound/soc/qcom/qdsp6/q6afe-dai.ko",
    "sound/soc/qcom/qdsp6/q6afe-clocks.ko",
    "sound/soc/qcom/qdsp6/q6adm.ko",
    "sound/soc/qcom/qdsp6/q6asm.ko",
    "sound/soc/qcom/qdsp6/q6asm-dai.ko",
    "sound/soc/qcom/qdsp6/q6routing.ko",
]
by_name = {p.name: p for p in kout.rglob("*.ko")}
visited, order = set(), []

def get_deps(p: Path):
    data = p.read_bytes()
    m = re.search(rb"\x00depends=([^\x00]*)\x00", data)
    if not m:
        return []
    return [x.strip() for x in m.group(1).decode("ascii", "ignore").split(",") if x.strip()]

def resolve(p: Path):
    if p.name in visited or p.name in already:
        return
    visited.add(p.name)
    for dep in get_deps(p):
        cand = by_name.get(f"{dep}.ko") or by_name.get(f"{dep.replace('_', '-')}.ko") or by_name.get(f"{dep.replace('-', '_')}.ko")
        if cand:
            resolve(cand)
    order.append(p)

for r in roots:
    rp = kout / r
    if rp.exists():
        resolve(rp)
    else:
        print("WARN missing ADSP module:", r)

with (dst / "modules.load").open("w") as f:
    for p in order:
        shutil.copy2(p, dst / p.name)
        f.write(p.name + "\n")
print("ADSP_MODULES:", [p.name for p in order])
PY
fi

# 生成 UFS 第一阶段 fstab
cat > "$OUT_DIR/work/fstab.tb371fc" <<'FSTAB'
/dev/block/by-name/misc /misc emmc defaults defaults
/dev/block/by-name/metadata /metadata ext4 noatime,nosuid,nodev wait,first_stage_mount,formattable
system /system ext4 ro wait,slotselect,logical,first_stage_mount
vendor /vendor erofs ro wait,slotselect,logical,first_stage_mount
FSTAB

# 生成高速 UFS 原生 /init（无 NCM、无 NBD、无宿主等待、直接 exec /first_stage_init）
cat > "$OUT_DIR/work/init" <<'INITSH'
#!/bin/busybox sh
bb=/bin/busybox
"$bb" mount -t devtmpfs devtmpfs /dev 2>/dev/null || true
"$bb" mount -t proc proc /proc 2>/dev/null || true
"$bb" mount -t sysfs sysfs /sys 2>/dev/null || true

log() {
    printf '<6>TB371FC-UFS-INIT: %s\n' "$1" > /dev/kmsg 2>/dev/null || true
}

log "starting ordinary UFS native boot"

# 1. Load QCA6390 WLAN + BT modules (initramfs has /lib/firmware/ath11k for Wi-Fi; BT fw is kernel builtin)
if [ -r /lib/modules/wlan/modules.load ]; then
    while read -r m; do
        [ -n "$m" ] || continue
        "$bb" insmod "/lib/modules/wlan/$m" 2>/dev/kmsg || log "WARN insmod wlan/$m"
    done < /lib/modules/wlan/modules.load
fi

# 2. Load Display, Backlight, Touch, Fuel Gauge, RTC
for m in tb371fc-ktz8866.ko panel-novatek-nt36523.ko nt36523_ts.ko mm8013.ko rtc-pm8xxx.ko; do
    if [ -r "/lib/modules/$m" ]; then
        "$bb" insmod "/lib/modules/$m" 2>/dev/kmsg || log "WARN insmod $m"
    fi
done

# 3. Load PM8150B Charger, ADC5, Type-C
if [ -r /lib/modules/pm8150b/modules.load ]; then
    while read -r m; do
        [ -n "$m" ] || continue
        "$bb" insmod "/lib/modules/pm8150b/$m" 2>/dev/kmsg || log "WARN insmod pm8150b/$m"
    done < /lib/modules/pm8150b/modules.load
fi

# 3.5 Load ADSP PAS & QDSP6 modules before SwitchRoot so adsp.mdt+b00..b18 load from initramfs
if [ -r /lib/modules/adsp/modules.load ]; then
    while read -r m; do
        [ -n "$m" ] || continue
        "$bb" insmod "/lib/modules/adsp/$m" 2>/dev/kmsg || log "WARN insmod adsp/$m"
    done < /lib/modules/adsp/modules.load
fi

# 4. Brief wait for Wi-Fi phy0 and ADSP remoteproc0 to finish initial firmware loads from initramfs
wrem=8
while [ "$wrem" -gt 0 ]; do
    phy_ok=0
    adsp_ok=1
    [ -d /sys/class/ieee80211/phy0 ] && phy_ok=1
    if [ -r /lib/modules/adsp/modules.load ]; then
        adsp_ok=1
        rp_cnt=0
        for rp in /sys/class/remoteproc/remoteproc*; do
            [ -r "$rp/state" ] || continue
            rp_cnt=$((rp_cnt + 1))
            if [ "$("$bb" cat "$rp/state" 2>/dev/null)" != "running" ]; then
                adsp_ok=0
            fi
        done
        [ "$rp_cnt" -eq 0 ] && adsp_ok=0
    fi
    if [ "$phy_ok" = "1" ] && [ "$adsp_ok" = "1" ]; then
        break
    fi
    "$bb" sleep 1
    wrem=$((wrem - 1))
done
if [ -d /sys/class/ieee80211/phy0 ]; then
    log "QCA6390 phy0 ready"
else
    log "WARN: phy0 not ready within 8s"
fi
for rp in /sys/class/remoteproc/remoteproc*; do
    [ -r "$rp/state" ] || continue
    log "remoteproc $(basename "$rp") name=$("$bb" cat "$rp/name" 2>/dev/null) state=$("$bb" cat "$rp/state" 2>/dev/null)"
done

log "unmounting temporary /sys /proc /dev and handing off to Android /first_stage_init"
"$bb" umount -l /sys/kernel/config 2>/dev/null || true
"$bb" umount -l /sys 2>/dev/null || true
"$bb" umount -l /proc 2>/dev/null || true
"$bb" umount -l /dev 2>/dev/null || true
exec /first_stage_init
INITSH
chmod 0755 "$OUT_DIR/work/init"

# 生成 cpio 清单
cat > "$OUT_DIR/work/ramdisk.files" <<EOF
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /mnt 0755 0 0
dir /debug_ramdisk 0755 0 0
dir /second_stage_resources 0755 0 0
dir /first_stage_ramdisk 0755 0 0
dir /system 0755 0 0
dir /vendor 0755 0 0
dir /metadata 0755 0 0
dir /lib 0755 0 0
dir /lib/modules 0755 0 0
dir /lib/modules/wlan 0755 0 0
dir /lib/modules/pm8150b 0755 0 0
dir /lib/modules/adsp 0755 0 0
dir /lib/firmware 0755 0 0
file /bin/busybox $SYSROOT/usr/bin/busybox 0755 0 0
file /init $OUT_DIR/work/init 0755 0 0
file /first_stage_init $FIRST_STAGE_INIT 0755 0 0
file /fstab.tb371fc $OUT_DIR/work/fstab.tb371fc 0644 0 0
file /lib/modules/tb371fc-ktz8866.ko $KERNEL_OUT/drivers/video/backlight/tb371fc-ktz8866.ko 0644 0 0
file /lib/modules/panel-novatek-nt36523.ko $KERNEL_OUT/drivers/gpu/drm/panel/panel-novatek-nt36523.ko 0644 0 0
file /lib/modules/nt36523_ts.ko $KERNEL_OUT/drivers/input/touchscreen/nt36523/nt36523_ts.ko 0644 0 0
file /lib/modules/mm8013.ko $KERNEL_OUT/drivers/power/supply/mm8013.ko 0644 0 0
file /lib/modules/rtc-pm8xxx.ko $KERNEL_OUT/drivers/rtc/rtc-pm8xxx.ko 0644 0 0
file /lib/modules/wlan/modules.load $OUT_DIR/wlan-mods/modules.load 0644 0 0
file /lib/modules/pm8150b/modules.load $OUT_DIR/pm8150b-mods/modules.load 0644 0 0
EOF

while read -r m; do
    [ -n "$m" ] || continue
    echo "file /lib/modules/wlan/$m $OUT_DIR/wlan-mods/$m 0644 0 0" >> "$OUT_DIR/work/ramdisk.files"
done < "$OUT_DIR/wlan-mods/modules.load"

while read -r m; do
    [ -n "$m" ] || continue
    echo "file /lib/modules/pm8150b/$m $OUT_DIR/pm8150b-mods/$m 0644 0 0" >> "$OUT_DIR/work/ramdisk.files"
done < "$OUT_DIR/pm8150b-mods/modules.load"

if [ -r "$OUT_DIR/adsp-mods/modules.load" ]; then
    echo "file /lib/modules/adsp/modules.load $OUT_DIR/adsp-mods/modules.load 0644 0 0" >> "$OUT_DIR/work/ramdisk.files"
    while read -r m; do
        [ -n "$m" ] || continue
        echo "file /lib/modules/adsp/$m $OUT_DIR/adsp-mods/$m 0644 0 0" >> "$OUT_DIR/work/ramdisk.files"
    done < "$OUT_DIR/adsp-mods/modules.load"
fi

# 添加 ath11k Wi-Fi 固件到 /lib/firmware/ath11k（以及可选 ADSP 固件到 /lib/firmware/qcom/sm8250）
python3 - "$WLAN_FW" "$ADSP_FW" "$ENABLE_ADSP" "$OUT_DIR/work/ramdisk.files" <<'PY'
import os, sys
from pathlib import Path
fw_root = Path(sys.argv[1])
adsp_root = Path(sys.argv[2])
enable_adsp = sys.argv[3] == "1"
out_list = Path(sys.argv[4])
lines = []
seen_dirs = set()
def add_tree(base_root: Path, sub: str):
    target = base_root / sub
    if not target.exists():
        return
    for root, dirs, files in os.walk(target):
        rel_dir = Path(root).relative_to(base_root)
        cur = Path("/lib/firmware")
        for part in rel_dir.parts:
            cur = cur / part
            if str(cur) not in seen_dirs:
                seen_dirs.add(str(cur))
                lines.append(f"dir {cur} 0755 0 0")
        for fn in sorted(files):
            src = Path(root) / fn
            lines.append(f"file /lib/firmware/{rel_dir}/{fn} {src} 0644 0 0")

add_tree(fw_root, "ath11k")
if enable_adsp and (adsp_root / "qcom/sm8250/adsp.mdt").exists():
    add_tree(adsp_root, "qcom/sm8250")
with out_list.open("a") as f:
    for l in lines:
        f.write(l + "\n")
print(f"Added {len(lines)} firmware entries to ramdisk (enable_adsp={enable_adsp})")
PY

"$GEN_INIT_CPIO" -t 0 "$OUT_DIR/work/ramdisk.files" | gzip -n -9 > "$OUT_DIR/work/ramdisk-ufs.cpio.gz"

echo "[5/6] 封装普通 boot_a.img（Android boot header v2, <= 96 MiB）"
CMDLINE="console=ttyMSM0,115200n8 rdinit=/init raid=noautodetect clk_ignore_unused panic=10 lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.boot_devices=soc@0/1d84000.ufshc androidboot.usbcontroller=a600000.usb androidboot.slot_suffix=_a androidboot.selinux=permissive androidboot.verifiedbootstate=orange qcom_wdt.arm_at_probe=1 watchdog.open_timeout=1120 cpuidle.off=1 cpufreq.off=1"

python3 -B "$MKBOOTIMG/mkbootimg.py" \
    --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --os_version 16.0.0 --os_patch_level 2026-01 \
    --cmdline "$CMDLINE" \
    --kernel "$KERNEL_OUT/arch/arm64/boot/Image.gz" \
    --ramdisk "$OUT_DIR/work/ramdisk-ufs.cpio.gz" \
    --dtb "$OUT_DIR/work/board-ufs.dtb" \
    --output "$OUT_DIR/transfer/boot_a.img"

BOOT_SIZE=$(stat -c%s "$OUT_DIR/transfer/boot_a.img")
echo "boot_a.img size = $BOOT_SIZE bytes (limit 100663296)"
test "$BOOT_SIZE" -le 100663296

mkdir -p "$OUT_DIR/work/readback"
python3 -B "$MKBOOTIMG/unpack_bootimg.py" --boot_img "$OUT_DIR/transfer/boot_a.img" --out "$OUT_DIR/work/readback"
cmp "$KERNEL_OUT/arch/arm64/boot/Image.gz" "$OUT_DIR/work/readback/kernel"
cmp "$OUT_DIR/work/board-ufs.dtb" "$OUT_DIR/work/readback/dtb"
cmp "$OUT_DIR/work/ramdisk-ufs.cpio.gz" "$OUT_DIR/work/readback/ramdisk"
echo "BOOT_A_READBACK_OK"

if [ "${SKIP_VENDOR:-0}" != "1" ]; then
echo "[6/6] 生成带实体 UFS userdata/metadata fstab 的 vendor-ufs.raw"
# 使用独立临时副本避免污染 Plan A vendor-pack/tree
UFS_VENDOR_TREE="$OUT_DIR/work/vendor-tree"
cp -a "$VENDOR_TREE" "$UFS_VENDOR_TREE"

cat > "$UFS_VENDOR_TREE/fstab0" <<'VFSTAB'
/dev/block/by-name/misc /misc emmc defaults defaults
/dev/block/by-name/metadata /metadata ext4 noatime,nosuid,nodev wait,first_stage_mount,formattable
/dev/block/by-name/userdata /data f2fs noatime,nosuid,nodev,discard latemount,wait,formattable,fileencryption=aes-256-xts:aes-256-cts:v2,metadata_encryption=aes-256-xts,keydirectory=/metadata/vold/tb371fc/metadata_encryption
VFSTAB
chown 0:0 "$UFS_VENDOR_TREE/fstab0"
chmod 0644 "$UFS_VENDOR_TREE/fstab0"
cp -a "$UFS_VENDOR_TREE/fstab0" "$UFS_VENDOR_TREE/etc/fstab.tb371fc"
cp -a "$UFS_VENDOR_TREE/fstab0" "$UFS_VENDOR_TREE/etc/fstab.qcom"

if ! grep -q "panel0-backlight" "$UFS_VENDOR_TREE/etc/ueventd.rc"; then
    printf '\n/sys/class/backlight/panel0-backlight brightness 0664 root system\n' >> "$UFS_VENDOR_TREE/etc/ueventd.rc"
fi

# 原生 USB configfs (ADB / MTP / PTP) 初始化脚本，适配 androidboot.hardware=tb371fc
cat > "$UFS_VENDOR_TREE/etc/init/init.tb371fc.usb.rc" <<'USBRC'
on boot
    mount configfs none /config
    mkdir /config/usb_gadget/g1 0770 shell shell
    mkdir /config/usb_gadget/g1/strings/0x409 0770 shell shell
    write /config/usb_gadget/g1/bcdUSB 0x0200
    write /config/usb_gadget/g1/idVendor 0x18d1
    write /config/usb_gadget/g1/idProduct 0x4ee7
    write /config/usb_gadget/g1/bcdDevice 0x0223
    write /config/usb_gadget/g1/strings/0x409/serialnumber ${ro.serialno}
    write /config/usb_gadget/g1/strings/0x409/manufacturer Lenovo
    write /config/usb_gadget/g1/strings/0x409/product TB371FC
    mkdir /config/usb_gadget/g1/functions/ffs.adb
    mkdir /config/usb_gadget/g1/functions/mtp.gs0
    mkdir /config/usb_gadget/g1/functions/ptp.gs1
    mkdir /config/usb_gadget/g1/configs/b.1 0770 shell shell
    mkdir /config/usb_gadget/g1/configs/b.1/strings/0x409 0770 shell shell
    write /config/usb_gadget/g1/configs/b.1/MaxPower 900
    write /config/usb_gadget/g1/os_desc/b_vendor_code 0x1
    write /config/usb_gadget/g1/os_desc/qw_sign "MSFT100"
    write /config/usb_gadget/g1/os_desc/use 1
    symlink /config/usb_gadget/g1/configs/b.1 /config/usb_gadget/g1/os_desc/b.1
    mkdir /dev/usb-ffs 0775 shell shell
    mkdir /dev/usb-ffs/adb 0770 shell shell
    mount functionfs adb /dev/usb-ffs/adb uid=2000,gid=2000
    setprop sys.usb.controller a600000.usb
    setprop sys.usb.configfs 1
    setprop sys.usb.ffs.aio_compat 1
USBRC
chown 0:0 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.usb.rc"
chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.usb.rc"

# 投放 ADSP + SLPI 保护域 JSON 清单及运行态固件（支持 SSR 自动恢复），自启动 pd-mapper 与主线 FastRPC hexagonrpcd
if [ "$ENABLE_ADSP" = "1" ] && [ -f "$ADSP_FW/qcom/sm8250/adspr.jsn" ]; then
    mkdir -p "$UFS_VENDOR_TREE/firmware_mnt/image" "$UFS_VENDOR_TREE/firmware/qcom/sm8250"
    cp -a "$ADSP_FW/qcom/sm8250/"*.jsn "$UFS_VENDOR_TREE/firmware_mnt/image/"
    chown -R 0:0 "$UFS_VENDOR_TREE/firmware_mnt/image"
    chmod 0644 "$UFS_VENDOR_TREE/firmware_mnt/image/"*.jsn

    # 投放 ADSP/SLPI 固件至 /vendor/firmware/qcom/sm8250/，确保 remoteproc 在运行态异常时可无缝热恢复，避免 SLPI 停留在 offline 导致 SensorService 卡死
    cp -a "$ADSP_FW/qcom/sm8250/"adsp.* "$ADSP_FW/qcom/sm8250/"slpi.* "$UFS_VENDOR_TREE/firmware/qcom/sm8250/" 2>/dev/null || true
    chown -R 0:0 "$UFS_VENDOR_TREE/firmware/qcom/sm8250"
    chmod 0644 "$UFS_VENDOR_TREE/firmware/qcom/sm8250/"* 2>/dev/null || true

    # 移除与主线 fastrpc 不兼容的原厂 sscrpcd/adsprpcd/cdsprpcd 启动脚本，避免 early_hal 抢占与日志刷屏
    for old_rc in "$UFS_VENDOR_TREE/etc/init/"*.rc; do
        [ -f "$old_rc" ] || continue
        if grep -qE '/vendor/bin/(sscrpcd|adsprpcd|cdsprpcd)' "$old_rc"; then
            sed -i '/^[[:space:]]*service[[:space:]]\+vendor\.\(sensors\|adsprpcd\|adsprpcd_audiopd\|cdsprpcd\)[[:space:]]/,/^[[:space:]]*$/s/^/# /' "$old_rc"
        fi
    done

    HEX_BIN="$WORK/sensors/hexagonrpcd"
    if [ -x "$HEX_BIN" ]; then
        cp -a "$HEX_BIN" "$UFS_VENDOR_TREE/bin/hexagonrpcd"
        chown 0:0 "$UFS_VENDOR_TREE/bin/hexagonrpcd"
        chmod 0755 "$UFS_VENDOR_TREE/bin/hexagonrpcd"
        mkdir -p "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/sensors" \
                 "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo" \
                 "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/acdb" \
                 "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/dsp/sdsp"
        ln -sfn /vendor/etc/sensors/config "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/sensors/config"
        ln -sfn /mnt/vendor/persist/sensors/registry "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/sensors/registry"
        ln -sfn /vendor/etc/sensors/sns_reg_config "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/sensors/sns_reg.conf"
        printf 'QRD\n' > "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo/hw_platform"
        printf '0\n' > "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo/platform_subtype_id"
        printf '0\n' > "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo/platform_subtype"
        printf '65536\n' > "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo/platform_version"
        printf '356\n' > "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo/soc_id"
        printf '2.1\n' > "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo/revision"
        chown -R 0:0 "$UFS_VENDOR_TREE/etc/hexagonrpcd-root"
    fi

    cat > "$UFS_VENDOR_TREE/etc/init/init.tb371fc.adsp.rc" <<'ADSPRC'
on fs
    mkdir /mnt/vendor/persist 0771 root system
    mount ext4 /dev/block/by-name/persist /mnt/vendor/persist noatime nosuid nodev

on late-fs
    start vendor.tb371fc_pd_mapper
    start vendor.tb371fc_hexagonrpcd_sdsp

service vendor.tb371fc_pd_mapper /vendor/bin/pd-mapper
    class core
    user root
    group root system

service vendor.tb371fc_hexagonrpcd_sdsp /vendor/bin/hexagonrpcd -f /dev/fastrpc-sdsp -d sdsp -s -R /vendor/etc/hexagonrpcd-root
    user root
    group root system
    disabled
ADSPRC
    chown 0:0 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.adsp.rc"
    chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.adsp.rc"
fi

mkfs.erofs -zlz4hc -T 0 --mount-point=/vendor "$OUT_DIR/transfer/vendor-ufs.raw" "$UFS_VENDOR_TREE"
rm -rf "$UFS_VENDOR_TREE"
(cd "$OUT_DIR/transfer" && sha256sum boot_a.img dtbo_a.img vendor-ufs.raw > SHA256SUMS)
else
echo "[6/6] SKIP_VENDOR=1，跳过 vendor-ufs.raw 重打"
(cd "$OUT_DIR/transfer" && sha256sum boot_a.img dtbo_a.img > SHA256SUMS)
fi
cat "$OUT_DIR/transfer/SHA256SUMS"
ln -sfn "$OUT_DIR" "$WORK/ufs-pack/latest"
echo "UFS_PACK_DONE=$OUT_DIR"
