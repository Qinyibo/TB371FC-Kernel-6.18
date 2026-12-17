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

ENABLE_C2_V4L2="${ENABLE_C2_V4L2:-1}"
ENABLE_MOCK_NETWORK_PROVIDER="${ENABLE_MOCK_NETWORK_PROVIDER:-0}"
# Check before touching any build output. Never silently change the credential
# provider on an image intended for userdata already using hardware Gatekeeper.
SKIP_VENDOR="${SKIP_VENDOR:-0}"
ENABLE_FINGERPRINT="${ENABLE_FINGERPRINT:-1}"
case "${SKIP_VENDOR}:${ENABLE_FINGERPRINT}" in
    0:0|0:1|1:0|1:1) ;;
    *)
        printf '%s\n' 'SKIP_VENDOR and ENABLE_FINGERPRINT must each be 0 or 1.' >&2
        exit 2
        ;;
esac
if [ "${1:-}" = "--check-config" ]; then
    printf 'Config accepted: SKIP_VENDOR=%s ENABLE_FINGERPRINT=%s (no build)\n' \
        "$SKIP_VENDOR" "$ENABLE_FINGERPRINT"
    exit 0
fi

WORK="${WORK:-/hy-tmp/ack-61865-planA}"
OUT_DIR="${OUT_DIR:-$WORK/ufs-pack/run-$(date +%Y%m%d-%H%M%S)}"
BASE_PAYLOAD="${BASE_PAYLOAD:-/hy-tmp/tb371fc-cloud-20261204/work/runs/resume-20261129.CJPjIV/device01-ncm-detach/payload}"
SYSROOT="${SYSROOT:-/hy-tmp/tb371fc-cloud-20261204/work/tool-cache/noble-arm64-r108/sysroot}"
MKBOOTIMG="${MKBOOTIMG:-$WORK/tools/mkbootimg}"
KERNEL_OUT="${KERNEL_OUT:-$WORK/out}"
KERNEL_SRC="${KERNEL_SRC:-$KERNEL_OUT/source}"
GEN_INIT_CPIO="$KERNEL_OUT/usr/gen_init_cpio"
FP_SRC="${FP_SRC:-$WORK/fp-src}"
REPO="${REPO:-$WORK/repo}"
WLAN_FW="${WLAN_FW:-$WORK/wlan-fw}"
ADSP_FW="${ADSP_FW:-$WORK/adsp-fw}"
ENABLE_ADSP="${ENABLE_ADSP:-1}"
ENABLE_VENUS="${ENABLE_VENUS:-1}"
ENABLE_QS_AUDIO="${ENABLE_QS_AUDIO:-1}"
QS_AUDIO_DIR="$WORK/audio-qs"
QS_CNT_SHA256="a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81"
VENUS_FW="${VENUS_FW:-$REPO/private-blobs/firmware/qcom/sm8250}"
VENUS_FW_NAME="qcom/tb371fc/venus.mdt"
LLVM_BIN="${LLVM_BIN:-$WORK/toolchain/linux-x86/clang-r596125/bin}"
VENDOR_TREE="${VENDOR_TREE:-$WORK/vendor-pack/tree}"
FP_VENDOR_TEMPLATE="${FP_VENDOR_TEMPLATE:-$VENDOR_TREE}"
FP_HAL_NAME="android.hardware.biometrics.fingerprint@2.1-service"
BOARD_DTB="${BOARD_DTB:-$WORK/pack/latest/payload/board.dtb}"
RECOVERY_TEMPLATE="${RECOVERY_TEMPLATE:-$WORK/inputs/recovery-a-full-rollback.img}"
CODEC2_ROOT="${CODEC2_ROOT:-$WORK/video-test/rpi-v4l2-files}"
CODEC2_COMPONENTS="${CODEC2_COMPONENTS:-$WORK/video-test/libv4l2_codec2_components-fix4.so}"
export PATH="$LLVM_BIN:/usr/sbin:/sbin:$PATH"

if [[ "${PREFLIGHT_ONLY:-0}" == 1 || "${REQUIRE_VERIFIED_C2:-0}" == 1 ]]; then
    missing=0
    require_file() {
        if [[ ! -s "$2" ]]; then printf 'Missing %s: %s\n' "$1" "$2" >&2; missing=1; fi
    }
    require_file kernel "$KERNEL_OUT/arch/arm64/boot/Image.gz"
    require_file kernel-ABI "$KERNEL_OUT/Module.symvers"
    if [[ "$ENABLE_FINGERPRINT" == 1 && "$SKIP_VENDOR" == 0 ]]; then
        for fp in tb371fc_qseecom_compat.ko sg.ko tb371fc_goodix_fp.ko tb371fc_km64_hmac_init; do
            require_file Goodix-input "$FP_SRC/$fp"
        done
        require_file Goodix-stock-HAL "$VENDOR_TREE/bin/hw/$FP_HAL_NAME"
        require_file Goodix-stock-service "$FP_VENDOR_TEMPLATE/etc/init/$FP_HAL_NAME.rc"
        require_file Goodix-stock-manifest "$FP_VENDOR_TEMPLATE/etc/vintf/manifest/$FP_HAL_NAME.xml"
    fi
    require_file initramfs-builder "$GEN_INIT_CPIO"
    require_file board-DTB "$BOARD_DTB"
    require_file DTBO-template "$RECOVERY_TEMPLATE"
    require_file base-initramfs "$BASE_PAYLOAD/initramfs.cpio.gz"
    require_file busybox "$SYSROOT/usr/bin/busybox"
    require_file boot-packer "$MKBOOTIMG/mkbootimg.py"
    require_file boot-unpacker "$MKBOOTIMG/unpack_bootimg.py"
    if [[ "${SKIP_VENDOR:-0}" != 1 ]]; then
        require_file vendor-ueventd "$VENDOR_TREE/etc/ueventd.rc"
        if [[ "$ENABLE_VENUS" == 1 && "$ENABLE_C2_V4L2" == 1 ]]; then
            require_file vendor-codec-list "$VENDOR_TREE/etc/media_codecs_c2.xml"
            require_file Codec2-service "$CODEC2_ROOT/bin/hw/android.hardware.media.c2-service-v4l2"
            require_file Codec2-HEVC-library "$CODEC2_ROOT/lib64/libv4l2_codec2_common-hevc.so"
            require_file Codec2-fixed-components "$CODEC2_COMPONENTS"
        fi
    elif [[ "${REQUIRE_VERIFIED_C2:-0}" == 1 ]]; then
        printf 'A complete candidate must include vendor.\n' >&2
        missing=1
    fi
    if [[ "$ENABLE_VENUS" == 1 ]]; then
        for fw in venus.mdt venus.b{02..10} venus.b19; do
            require_file Venus-firmware "$VENUS_FW/$fw"
        done
    elif [[ "${REQUIRE_VERIFIED_C2:-0}" == 1 ]]; then
        printf 'A complete candidate must include Venus.\n' >&2
        missing=1
    fi
    if [[ "${REQUIRE_VERIFIED_C2:-0}" == 1 && "$ENABLE_C2_V4L2" != 1 ]]; then
        printf 'Required hardware Codec2 path is disabled.\n' >&2
        missing=1
    fi
    [[ "$missing" == 0 ]] || exit 2
    if [[ "${PREFLIGHT_ONLY:-0}" == 1 ]]; then
        printf 'UFS_PREFLIGHT_OK (paths only; no ABI or runtime validation)\n'
        exit 0
    fi
fi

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

python3 - "$RECOVERY_TEMPLATE" "$MKBOOTIMG" "$OUT_DIR/work/ordinary-boot.dtbo" "$OUT_DIR/transfer/dtbo_a.img" <<'PY'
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
cp "$BOARD_DTB" "$OUT_DIR/work/board-ufs.dtb"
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

# Enable USB OTG dual-role switching between DWC3 (usb@a600000) and PM8150B Type-C (typec@1500)
if 'usb-role-switch;' not in dts and 'usb@a600000 {' in dts and 'typec@1500 {' in dts:
    ph_dwc3_ep = new_ph + 1
    ph_typec_ep = new_ph + 2
    new_ph += 2

    m_usb = re.search(r'(usb@a600000\s*\{.*?)(dr_mode\s*=\s*"peripheral";)(.*?port@0\s*\{\s*reg\s*=\s*<0x00>;\s*endpoint\s*\{)\s*(\};)', dts, flags=re.S)
    assert m_usb, "Could not match usb@a600000 dr_mode/port@0/endpoint"
    usb_repl = (
        m_usb.group(1)
        + 'dr_mode = "otg";\n\t\t\t\tusb-role-switch;\n\t\t\t\trole-switch-default-mode = "peripheral";'
        + m_usb.group(3)
        + f'\n\t\t\t\t\t\t\tphandle = <0x{ph_dwc3_ep:x}>;\n\t\t\t\t\t\t\tremote-endpoint = <0x{ph_typec_ep:x}>;\n\t\t\t\t\t\t'
        + m_usb.group(4)
    )
    dts = dts[:m_usb.start()] + usb_repl + dts[m_usb.end():]

    m_tc = re.search(r'(typec@1500\s*\{)(.*?)(connector\s*\{\s*compatible\s*=\s*"usb-c-connector";\s*)(power-role\s*=\s*"sink";\s*data-role\s*=\s*"device";)(.*?)(\n\t\t\t\t\t\};)', dts, flags=re.S)
    assert m_tc, "Could not match typec@1500 connector"
    # 查找 vreg_l2a phandle（供 PM8150B PD PHY 3.072V 供电）
    m_l2a = re.search(r'regulator-name = "vreg_l2a";.*?phandle = <0x([0-9a-f]+)>;', dts, flags=re.S)
    assert m_l2a, "Could not find vreg_l2a phandle for pm8150b pdphy"
    ph_l2a = m_l2a.group(1)

    tc_hdr = m_tc.group(2)
    tc_hdr = tc_hdr.replace('compatible = "qcom,pmi632-typec";', 'compatible = "qcom,pm8150b-typec";')
    tc_hdr = tc_hdr.replace('reg = <0x1500>;', 'reg = <0x1500 0x1700>;')
    # 补齐 pdphy@1700 的 8 路中断（0x02 0x17 0x00..0x07 0x01）
    pd_irqs = (
        ' 0x02 0x17 0x00 0x01 0x02 0x17 0x01 0x01'
        ' 0x02 0x17 0x02 0x01 0x02 0x17 0x03 0x01'
        ' 0x02 0x17 0x04 0x01 0x02 0x17 0x05 0x01'
        ' 0x02 0x17 0x06 0x01 0x02 0x17 0x07 0x01'
    )
    tc_hdr = re.sub(r'(interrupts = <[^>]+)(>;)', r'\1' + pd_irqs + r'\2', tc_hdr, count=1)
    pd_irq_names = r'\0sig-tx\0sig-rx\0msg-tx\0msg-rx\0msg-tx-failed\0msg-tx-discarded\0msg-rx-discarded\0fr-swap'
    tc_hdr = re.sub(r'(interrupt-names = "[^"]+)(";)', r'\1' + pd_irq_names + r'\2', tc_hdr, count=1)
    if 'vdd-pdphy-supply' not in tc_hdr:
        tc_hdr = tc_hdr.replace(
            'status = "okay";',
            f'vdd-pdphy-supply = <0x{ph_l2a}>;\n\t\t\t\t\tstatus = "okay";',
            1,
        )

    tc_body = re.sub(r'\s*pd-disable;\s*', '\n\t\t\t\t\t\t', m_tc.group(5))
    # PDO_FIXED(5000,1500,DUAL_ROLE|USB_COMM|DATA_SWAP)=0x26019096
    # PDO_FIXED(5000,3000,DUAL_ROLE|USB_COMM|DATA_SWAP)=0x2601912c
    # PDO_FIXED(9000,3000,0)=0x0002d12c
    # PDO_PPS_APDO(3300,11000,4000)=0xc0dc2150
    tc_pdos = (
        '\n\t\t\t\t\t\tself-powered;'
        '\n\t\t\t\t\t\top-sink-microwatt = <0xe4e1c0>;'
        '\n\t\t\t\t\t\tsource-pdos = <0x26019096>;'
        '\n\t\t\t\t\t\tsink-pdos = <0x2601912c 0x0002d12c 0xc0dc2150>;'
    )
    tc_ports = (
        f'\n\n\t\t\t\t\t\tports {{\n'
        f'\t\t\t\t\t\t\t#address-cells = <0x01>;\n'
        f'\t\t\t\t\t\t\t#size-cells = <0x00>;\n\n'
        f'\t\t\t\t\t\t\tport@0 {{\n'
        f'\t\t\t\t\t\t\t\treg = <0x00>;\n\n'
        f'\t\t\t\t\t\t\t\tendpoint {{\n'
        f'\t\t\t\t\t\t\t\t\tphandle = <0x{ph_typec_ep:x}>;\n'
        f'\t\t\t\t\t\t\t\t\tremote-endpoint = <0x{ph_dwc3_ep:x}>;\n'
        f'\t\t\t\t\t\t\t\t}};\n'
        f'\t\t\t\t\t\t\t}};\n'
        f'\t\t\t\t\t\t}};'
    )
    tc_repl = (
        m_tc.group(1)
        + tc_hdr
        + m_tc.group(3)
        + 'power-role = "dual";\n\t\t\t\t\t\ttry-power-role = "sink";\n\t\t\t\t\t\tdata-role = "dual";'
        + tc_body
        + tc_pdos
        + tc_ports
        + m_tc.group(6)
    )
    dts = dts[:m_tc.start()] + tc_repl + dts[m_tc.end():]
    print(f"Enabled USB OTG dual-role + PM8150B PD 3.0/PPS (l2a=0x{ph_l2a}, dwc3_ep=0x{ph_dwc3_ep:x} <-> typec_ep=0x{ph_typec_ep:x})")

# Configure LPI DMIC01/23/45 active pinctrl states and bind to lpass-va-macro (codec@3370000)
if 'dmic23-active-state' not in dts and 'dmic01-active-state {' in dts and 'codec@3370000 {' in dts:
    ph_dmic01 = new_ph + 1
    ph_dmic23 = new_ph + 2
    ph_dmic45 = new_ph + 3
    new_ph += 3

    dts = dts.replace(
        '\t\t\tdmic01-active-state {',
        f'\t\t\tdmic01-active-state {{\n\t\t\t\tphandle = <0x{ph_dmic01:x}>;',
        1,
    )
    extra_dmics = (
        f'\n\n\t\t\tdmic23-active-state {{\n'
        f'\t\t\t\tphandle = <0x{ph_dmic23:x}>;\n\n'
        f'\t\t\t\tclk-pins {{\n'
        f'\t\t\t\t\tpins = "gpio8";\n'
        f'\t\t\t\t\tfunction = "dmic2_clk";\n'
        f'\t\t\t\t\tdrive-strength = <0x08>;\n'
        f'\t\t\t\t\toutput-high;\n'
        f'\t\t\t\t}};\n\n'
        f'\t\t\t\tdata-pins {{\n'
        f'\t\t\t\t\tpins = "gpio9";\n'
        f'\t\t\t\t\tfunction = "dmic2_data";\n'
        f'\t\t\t\t\tdrive-strength = <0x08>;\n'
        f'\t\t\t\t}};\n'
        f'\t\t\t}};\n\n'
        f'\t\t\tdmic45-active-state {{\n'
        f'\t\t\t\tphandle = <0x{ph_dmic45:x}>;\n\n'
        f'\t\t\t\tclk-pins {{\n'
        f'\t\t\t\t\tpins = "gpio12";\n'
        f'\t\t\t\t\tfunction = "dmic3_clk";\n'
        f'\t\t\t\t\tdrive-strength = <0x08>;\n'
        f'\t\t\t\t\toutput-high;\n'
        f'\t\t\t\t}};\n\n'
        f'\t\t\t\tdata-pins {{\n'
        f'\t\t\t\t\tpins = "gpio13";\n'
        f'\t\t\t\t\tfunction = "dmic3_data";\n'
        f'\t\t\t\t\tdrive-strength = <0x08>;\n'
        f'\t\t\t\t}};\n'
        f'\t\t\t}};'
    )
    m_d01_end = re.search(r'(\t\t\tdmic01-sleep-state\s*\{.*?\n\t\t\t\};)', dts, flags=re.S)
    assert m_d01_end, "Could not find dmic01-sleep-state"
    dts = dts[:m_d01_end.end()] + extra_dmics + dts[m_d01_end.end():]

    dts = dts.replace(
        'compatible = "qcom,sm8250-lpass-va-macro";',
        f'compatible = "qcom,sm8250-lpass-va-macro";\n\t\t\tqcom,dmic-sample-rate = <0x927c0>;\n\t\t\tpinctrl-names = "default";\n\t\t\tpinctrl-0 = <0x{ph_dmic01:x} 0x{ph_dmic23:x} 0x{ph_dmic45:x}>;',
        1,
    )
    print(f"Configured DMIC01/23/45 pinctrl (0x{ph_dmic01:x}/0x{ph_dmic23:x}/0x{ph_dmic45:x}) on lpass-va-macro")

# Enable rxmacro/txmacro + SoundWire swr1/swr2 + WCD938x codec (provides MIC BIAS1/3/4 1.8V for onboard DMICs)
if 'compatible = "qcom,wcd9380-codec";' not in dts and 'soundwire@3210000 {' in dts and 'soundwire@3230000 {' in dts:
    m_s4a = re.search(r'regulator-name = "vreg_s4a";.*?phandle = <0x([0-9a-f]+)>;', dts, flags=re.S)
    m_bob = re.search(r'regulator-name = "vreg_bob";.*?phandle = <0x([0-9a-f]+)>;', dts, flags=re.S)
    m_tlmm = re.search(r'pinctrl@f100000\s*\{.*?phandle = <0x([0-9a-f]+)>;', dts, flags=re.S)
    assert m_s4a and m_bob and m_tlmm, "Missing vreg_s4a / vreg_bob / tlmm phandle"
    ph_s4a, ph_bob, ph_tlmm = m_s4a.group(1), m_bob.group(1), m_tlmm.group(1)

    ph_wcd_rx = new_ph + 1
    ph_wcd_tx = new_ph + 2
    ph_wcd_codec = new_ph + 3
    new_ph += 3

    for node_hdr in ('rxmacro@3200000 {', 'txmacro@3220000 {'):
        idx = dts.find(node_hdr)
        assert idx != -1
        sub_end = dts.find('\n\t\t};', idx)
        sub = dts[idx:sub_end].replace('status = "disabled";', 'status = "okay";', 1)
        dts = dts[:idx] + sub + dts[sub_end:]

    m_swr1 = re.search(r'(soundwire@3210000\s*\{.*?)(status = "disabled";)(.*?)(\n\t\t\};)', dts, flags=re.S)
    assert m_swr1
    swr1_child = (
        f'\n\n\t\t\twcd9380-rx@0,4 {{\n'
        f'\t\t\t\tcompatible = "sdw20217010d00";\n'
        f'\t\t\t\treg = <0x00 0x04>;\n'
        f'\t\t\t\tqcom,rx-port-mapping = <0x01 0x02 0x03 0x04 0x05>;\n'
        f'\t\t\t\tphandle = <0x{ph_wcd_rx:x}>;\n'
        f'\t\t\t}};'
    )
    dts = dts[:m_swr1.start()] + m_swr1.group(1) + 'status = "okay";' + m_swr1.group(3) + swr1_child + m_swr1.group(4) + dts[m_swr1.end():]

    m_swr2 = re.search(r'(soundwire@3230000\s*\{.*?)(status = "disabled";)(.*?)(\n\t\t\};)', dts, flags=re.S)
    assert m_swr2
    swr2_child = (
        f'\n\n\t\t\twcd9380-tx@0,3 {{\n'
        f'\t\t\t\tcompatible = "sdw20217010d00";\n'
        f'\t\t\t\treg = <0x00 0x03>;\n'
        f'\t\t\t\tqcom,tx-port-mapping = <0x02 0x03 0x04 0x05>;\n'
        f'\t\t\t\tphandle = <0x{ph_wcd_tx:x}>;\n'
        f'\t\t\t}};'
    )
    dts = dts[:m_swr2.start()] + m_swr2.group(1) + 'status = "okay";' + m_swr2.group(3) + swr2_child + m_swr2.group(4) + dts[m_swr2.end():]

    wcd_node = (
        f'\n\taudio-codec {{\n'
        f'\t\tcompatible = "qcom,wcd9380-codec";\n'
        f'\t\treset-gpios = <0x{ph_tlmm} 0x20 0x01>;\n'
        f'\t\tvdd-buck-supply = <0x{ph_s4a}>;\n'
        f'\t\tvdd-rxtx-supply = <0x{ph_s4a}>;\n'
        f'\t\tvdd-io-supply = <0x{ph_s4a}>;\n'
        f'\t\tvdd-mic-bias-supply = <0x{ph_bob}>;\n'
        f'\t\tqcom,micbias1-microvolt = <0x1b7740>;\n'
        f'\t\tqcom,micbias2-microvolt = <0x1b7740>;\n'
        f'\t\tqcom,micbias3-microvolt = <0x1b7740>;\n'
        f'\t\tqcom,micbias4-microvolt = <0x1b7740>;\n'
        f'\t\tqcom,rx-device = <0x{ph_wcd_rx:x}>;\n'
        f'\t\tqcom,tx-device = <0x{ph_wcd_tx:x}>;\n'
        f'\t\t#sound-dai-cells = <0x01>;\n'
        f'\t\tphandle = <0x{ph_wcd_codec:x}>;\n'
        f'\t}};\n'
    )
    chosen_pos = dts.find('\n\tchosen {')
    assert chosen_pos != -1
    dts = dts[:chosen_pos] + wcd_node + dts[chosen_pos:]
    print(f"Enabled rxmacro/txmacro + swr1/swr2 + wcd9380-codec (s4a=0x{ph_s4a}, bob=0x{ph_bob}, tlmm=0x{ph_tlmm})")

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
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/metadata" fsmgr_flags "wait,first_stage_mount"

fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" dev "/dev/block/by-name/misc"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" type "emmc"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" mnt_flags "defaults"
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$BASE/misc" fsmgr_flags "defaults"

# 启用 SMB1396 (35W PPS 2:1 电荷泵, i2c16@888000)、PS5169 (DP redriver, i2c9@a84000)、CTN730 (磁吸笔充电, i2c1@984000) 所在 I2C 总线
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@8c0000/i2c@888000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@8c0000/i2c@888000 clock-frequency 400000
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a84000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a84000 clock-frequency 400000
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@9c0000/i2c@984000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@9c0000/i2c@984000 clock-frequency 400000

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

if [ "$ENABLE_VENUS" = "1" ]; then
    fdtput -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/clock-controller@abf0000 status okay
    fdtput -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/video-codec@aa00000 status okay
    fdtput -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/video-codec@aa00000 firmware-name "$VENUS_FW_NAME"
fi

if [ "$ENABLE_QS_AUDIO" = "1" ] && [ -f "$QS_AUDIO_DIR/port-qs-diagnostic-pinmux.py" ]; then
    TLMM_PH_QS=$(fdtget -t x "$OUT_DIR/work/board-ufs.dtb" /soc@0/pinctrl@f100000 phandle)
    # 0. 禁用占用 GPIO117/118 的 QUP UART2，释放 0x35/0x36 TFA9894 复位引脚
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@9c0000/serial@988000 status "disabled"

    # 1. 创建 Primary TDM RX 端点 dai@18 及 ASM MultiMedia1 前端 dai@0
    AFE_TDM="/soc@0/remoteproc@17300000/glink-edge/apr/service@4/dais/dai@18"
    fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$AFE_TDM" reg 18
    fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$AFE_TDM" qcom,tdm-sync-mode 0
    fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$AFE_TDM" qcom,tdm-sync-src 1
    fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$AFE_TDM" qcom,tdm-data-out 0
    fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$AFE_TDM" qcom,tdm-invert-sync 1
    fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$AFE_TDM" qcom,tdm-data-delay 1
    fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$AFE_TDM" qcom,tdm-data-align 0

    ASM_DAIS="/soc@0/remoteproc@17300000/glink-edge/apr/service@7/dais"
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "$ASM_DAIS" "#address-cells" 1
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "$ASM_DAIS" "#size-cells" 0
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "${ASM_DAIS}/dai@0" reg 0
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "${ASM_DAIS}/dai@0" direction 2
    # 增加 VA_CODEC_DMA_TX_0 (110 = 0x6e)、TX_CODEC_DMA_TX_3 (120 = 0x78) 与 MultiMedia2 capture (reg=1, direction=1) 支持板载麦克风录音
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "/soc@0/remoteproc@17300000/glink-edge/apr/service@4/dais/dai@6e" reg 110
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "/soc@0/remoteproc@17300000/glink-edge/apr/service@4/dais/dai@78" reg 120
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "${ASM_DAIS}/dai@1" reg 1
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "${ASM_DAIS}/dai@1" direction 1

    # 2. 通过安全门控脚本绑定 pri-mi2s-active-state 至 q6afe-dais
    DTB_IN_SHA=$(sha256sum "$OUT_DIR/work/board-ufs.dtb" | awk '{print $1}')
    python3 "$QS_AUDIO_DIR/port-qs-diagnostic-pinmux.py" \
        "$OUT_DIR/work/board-ufs.dtb" "$OUT_DIR/work/board-ufs-qs.dtb" \
        --input-sha256 "$DTB_IN_SHA"
    mv "$OUT_DIR/work/board-ufs-qs.dtb" "$OUT_DIR/work/board-ufs.dtb"

    # 3. 启用 i2c@884000 及四颗 TFA9894 QS 功放节点（0x34..0x37，带原厂 reset-gpio 115/117/118/116）
    I2C_AMP="/soc@0/geniqup@8c0000/i2c@884000"
    fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$I2C_AMP" status "okay"
    fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "$I2C_AMP" clock-frequency 400000
    for spec in "34:73:Primary Left" "35:75:Primary Right" "36:76:Secondary Left" "37:74:Secondary Right"; do
        addr="${spec%%:*}"
        rest="${spec#*:}"
        rst_hex="${rest%%:*}"
        prefix="${rest#*:}"
        node="${I2C_AMP}/tfa98xx@${addr}"
        fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$node" compatible "nxp,tfa9894" "tfa,tfa98xx"
        fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$node" reg "$addr"
        fdtput -p -t x "$OUT_DIR/work/board-ufs.dtb" "$node" reset-gpio "${TLMM_PH_QS}" "${rst_hex}" 0
        fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "$node" reset-polarity 1
        fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$node" sound-name-prefix "$prefix"
        fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" "$node" "#sound-dai-cells" 1
        fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" "$node" status "okay"
    done
    echo "DTB: disabled serial@988000, enabled QS Primary TDM (dai@18 + pinmux) + four TFA9894 amps (0x34..0x37, rst=115/117/118/116)"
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

# 默认启用已实机验收的后摄 S5K4H7 + CAMCC + CCI0 + CAMSS（可通过 ENABLE_REAR_CAMERA=0 关闭）
if [ "${ENABLE_REAR_CAMERA:-1}" = "1" ]; then
    python3 - "$OUT_DIR/work/board-ufs.dtb" <<'PY'
import os, re, subprocess, sys
dtb = sys.argv[1]
def cmd(*a): return subprocess.check_output(a, text=True).strip()
def rd(n, k, t="s"): return cmd("fdtget", "-t", t, dtb, n, k)
def hx(n, k): return int(rd(n, k, "x"), 16)
def put(n, k, t, *v): cmd("fdtput", "-t", t, dtb, n, k, *[str(x) for x in v])
def nodes(n): return cmd("fdtget", "-l", dtb, n).splitlines()
def create(n):
    parent, name = n.rsplit("/", 1)
    if name not in nodes(parent or "/"):
        cmd("fdtput", "-c", dtb, n)

soc = "/soc@0"
camcc = soc + "/clock-controller@ad00000"
cci = soc + "/cci@ac4f000"
cam = soc + "/camss@ac6a000"
pin = soc + "/pinctrl@f100000"
rsc = soc + "/rsc@18200000"
pa = rsc + "/regulators-0"
pc = rsc + "/regulators-1"

put(camcc, "status", "s", "okay")
put(cci, "status", "s", "okay")

old = cmd("dtc", "-q", "-I", "dtb", "-O", "dts", dtb)
vals = [int(x, 16) for x in re.findall(r"^\s*(?:linux,)?phandle = <(0x[0-9a-f]+)>;", old, re.M)]
nextid = max(vals) + 1
def handle(node):
    global nextid
    cur = nextid; nextid += 1
    put(node, "phandle", "x", f"{cur:x}")
    return f"{cur:x}"
def rail(parent, name, label, uv):
    n = parent + "/" + name
    if name not in nodes(parent):
        create(n)
    put(n, "regulator-name", "s", label)
    put(n, "regulator-min-microvolt", "u", uv)
    put(n, "regulator-max-microvolt", "u", uv)
    return handle(n)

put(pc, "vdd-l2-l3-supply", "x", f'{hx(pc + "/smps8", "phandle"):x}')
vdda = rail(pa, "ldo13", "tb371fc_cam_rear_avdd", 2800000)
vddd = rail(pc, "ldo3", "tb371fc_cam_rear_dvdd", 1200000)
vddio = rail(pc, "ldo5", "tb371fc_cam_vio", 1800000)

pinstate = pin + "/tb371fc-rear-id-state"
create(pinstate)
state = handle(pinstate)
for sub, gpio, fn, ma, bias in (
    ("reset-pins", "gpio93", "gpio", 2, "bias-pull-down"),
    ("mclk-pins", "gpio94", "cam_mclk", 16, "bias-disable"),
):
    node = pinstate + "/" + sub
    create(node)
    put(node, "pins", "s", gpio)
    put(node, "function", "s", fn)
    put(node, "drive-strength", "u", ma)
    put(node, bias, "s")

bus = cci + "/i2c-bus@0"
sensor = bus + "/camera@10"
create(sensor)
put(sensor, "compatible", "s", "samsung,s5k4h7")
put(sensor, "reg", "u", 16)
cc = f"{hx(camcc, 'phandle'):x}"
for key in ("clocks", "assigned-clocks"):
    put(sensor, key, "x", cc, "49")
put(sensor, "assigned-clock-rates", "u", 24000000)
put(sensor, "reset-gpios", "x", f"{hx(pin, 'phandle'):x}", "5d", "1")
put(sensor, "pinctrl-names", "s", "default")
put(sensor, "pinctrl-0", "x", state)
for key, v in (("vdda", vdda), ("vddd", vddd), ("vddio", vddio)):
    put(sensor, key + "-supply", "x", v)

create(sensor + "/port")
rear = sensor + "/port/endpoint"
phy = cam + "/ports/port@0/endpoint"
create(rear); create(phy)
rear_h = handle(rear); phy_h = handle(phy)
put(rear, "clock-lanes", "u", 0)
put(rear, "data-lanes", "u", 1, 2, 3, 4)
put(rear, "link-frequencies", "x", "0", f"{366000000:x}")
put(rear, "remote-endpoint", "x", phy_h)
put(phy, "clock-lanes", "u", 7)
put(phy, "data-lanes", "u", 0, 1, 2, 3)
put(phy, "bus-type", "u", 4)
put(phy, "remote-endpoint", "x", rear_h)

put(cam, "vdda-phy-supply", "x", f"{hx(pa + '/ldo5', 'phandle'):x}")
put(cam, "vdda-pll-supply", "x", f"{hx(pa + '/ldo9', 'phandle'):x}")

# 后摄 GT9772 VCM 自动对焦马达（仅 PMIC C ldoc7 2.800V + CCI0 bus 0 @0x0c）
put(pc, "vdd-l7-l11-supply", "x", f'{hx(pc + "/bob", "phandle"):x}')
vaf = rail(pc, "ldo7", "tb371fc_rear_vaf", 2800000)
focus = bus + "/focus@c"
create(focus)
put(focus, "compatible", "s", "lenovo,tb371fc-gt9772")
put(focus, "reg", "u", 12)
put(focus, "vaf-supply", "x", vaf)

# 前摄 HI1339（独立 CCI1 + PMIC C ldo2 1.104V / ldo4 2.800V + CSIPHY1 -> port@1）
if os.environ.get("ENABLE_FRONT_CAMERA", "1") == "1":
    cci1 = soc + "/cci@ac50000"
    put(cci1, "status", "s", "okay")
    f_vddd = rail(pc, "ldo2", "tb371fc_front_dig", 1104000)
    f_vdda = rail(pc, "ldo4", "tb371fc_front_ana", 2800000)
    fpin = pin + "/tb371fc-front-id-state"
    create(fpin)
    fstate = handle(fpin)
    for sub, gpio, fn, ma, bias in (
        ("reset-pins", "gpio92", "gpio", 2, "bias-pull-down"),
        ("mclk-pins", "gpio95", "cam_mclk", 16, "bias-disable"),
    ):
        node = fpin + "/" + sub
        create(node)
        put(node, "pins", "s", gpio)
        put(node, "function", "s", fn)
        put(node, "drive-strength", "u", ma)
        put(node, bias, "s")
    fbus = cci1 + "/i2c-bus@0"
    fsensor = fbus + "/camera@20"
    create(fsensor)
    put(fsensor, "compatible", "s", "lenovo,tb371fc-hi1339-raw")
    put(fsensor, "reg", "u", 32)
    for key in ("clocks", "assigned-clocks"):
        put(fsensor, key, "x", cc, "4b")
    put(fsensor, "assigned-clock-rates", "u", 24000000)
    put(fsensor, "reset-gpios", "x", f"{hx(pin, 'phandle'):x}", "5c", "1")
    put(fsensor, "pinctrl-names", "s", "default")
    put(fsensor, "pinctrl-0", "x", fstate)
    for key, v in (("vdda", f_vdda), ("vddd", f_vddd), ("vddio", vddio)):
        put(fsensor, key + "-supply", "x", v)
    create(fsensor + "/port")
    front = fsensor + "/port/endpoint"
    fphy = cam + "/ports/port@1/endpoint"
    create(front); create(fphy)
    front_h = handle(front); fphy_h = handle(fphy)
    put(front, "clock-lanes", "u", 0)
    put(front, "data-lanes", "u", 1, 2, 3, 4)
    put(front, "link-frequencies", "x", "0", f"{624000000:x}")
    put(front, "remote-endpoint", "x", fphy_h)
    put(fphy, "clock-lanes", "u", 7)
    put(fphy, "data-lanes", "u", 0, 1, 2, 3)
    put(fphy, "bus-type", "u", 4)
    put(fphy, "remote-endpoint", "x", front_h)

put(cam, "status", "s", "okay")

# 启用 PM8150L 物理闪光灯/手电筒（qcom-spmi-pmic.c 要求 2-USID 的 pmic@5 必须存在兄弟节点 pmic@4）
spmi = soc + "/spmi@c440000"
pm4 = spmi + "/pmic@4"
if "pmic@4" not in nodes(spmi):
    create(pm4)
    put(pm4, "compatible", "s", "qcom,pm8150l", "qcom,spmi-pmic")
    put(pm4, "reg", "u", 4, 0)
    put(pm4, "#address-cells", "u", 1)
    put(pm4, "#size-cells", "u", 0)
pm5 = spmi + "/pmic@5"
if "pmic@5" not in nodes(spmi):
    create(pm5)
    put(pm5, "compatible", "s", "qcom,pm8150l", "qcom,spmi-pmic")
    put(pm5, "reg", "u", 5, 0)
    put(pm5, "#address-cells", "u", 1)
    put(pm5, "#size-cells", "u", 0)
flash = pm5 + "/led-controller@d300"
if "led-controller@d300" not in nodes(pm5):
    create(flash)
    put(flash, "compatible", "s", "qcom,pm8150l-flash-led", "qcom,spmi-flash-led")
    put(flash, "reg", "u", 0xd300)
put(flash, "status", "s", "okay")
fl0 = flash + "/led-0"
if "led-0" not in nodes(flash):
    create(fl0)
put(fl0, "function", "s", "flash")
put(fl0, "color", "u", 0)
put(fl0, "led-sources", "u", 1)
put(fl0, "led-max-microamp", "u", 300000)
put(fl0, "flash-max-microamp", "u", 1000000)
put(fl0, "flash-max-timeout-us", "u", 1280000)

# 启用 Goodix 电源键指纹节点（PM8150L LDO11 3.304V HPM + TLMM GPIO23 IRQ + GPIO85 reset）
fp_vdd = pc + "/ldo11"
if "ldo11" not in nodes(pc):
    create(fp_vdd)
put(fp_vdd, "regulator-name", "s", "tb371fc_fp_vdd")
put(fp_vdd, "regulator-min-microvolt", "u", 3304000)
put(fp_vdd, "regulator-max-microvolt", "u", 3304000)
put(fp_vdd, "regulator-initial-mode", "u", 3)
fp_vdd_h = handle(fp_vdd)
tlmm_h = hx(pin, "phandle")
fp_node = soc + "/goodix_fp"
if "goodix_fp" not in nodes(soc):
    create(fp_node)
put(fp_node, "compatible", "s", "goodix,fingerprint")
put(fp_node, "fp-irq-gpios", "x", f"{tlmm_h:x}", "17", "0")
put(fp_node, "fp-reset-gpios", "x", f"{tlmm_h:x}", "55", "0")
put(fp_node, "goodix_vdd-supply", "x", fp_vdd_h)
put(fp_node, "status", "s", "okay")

print("DTB: enabled dual camera + PM8150L flash LED + Goodix fingerprint (ldoc11 3.304V HPM, irq=23, rst=85)")
PY
fi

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
    (chg_dir / "qcom_pm8150b_charger.ko" if (chg_dir / "qcom_pm8150b_charger.ko").is_file()
     else kout / "drivers/power/supply/qcom_pm8150b_charger.ko"),
    kout / "drivers/usb/typec/tcpm/qcom/qcom_pmic_tcpm.ko",
    kout / "drivers/gpu/drm/bridge/aux-bridge.ko",
    kout / "drivers/gpu/drm/bridge/aux-hpd-bridge.ko",
    kout / "drivers/phy/qualcomm/phy-qcom-qmp-combo.ko",
    kout / "drivers/usb/typec/altmodes/typec_displayport.ko",
    kout / "drivers/usb/typec/mux/ps5169.ko",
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

# 启用 SMB1396 (35W PPS 2:1 电荷泵, i2c16@888000)、PS5169 (DP redriver, i2c9@a84000)、CTN730 (磁吸笔充电, i2c1@984000) 所在 I2C 总线
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@8c0000/i2c@888000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@8c0000/i2c@888000 clock-frequency 400000
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a84000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@ac0000/i2c@a84000 clock-frequency 400000
fdtput -p -ts "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@9c0000/i2c@984000 status "okay"
fdtput -p -t u "$OUT_DIR/work/board-ufs.dtb" /soc@0/geniqup@9c0000/i2c@984000 clock-frequency 400000

# 启用 Type-C DP Alt-Mode (PM8150B Type-C <-> PS5169@28 on i2c-9 <-> usb_1_qmpphy <-> mdss_dp)
if [ "${ENABLE_DP_ALTMODE:-1}" = "1" ]; then
    python3 - "$OUT_DIR/work/board-ufs.dtb" <<'DPPY'
import re, subprocess, sys
dtb = sys.argv[1]
dts = subprocess.check_output(["dtc", "-q", "-I", "dtb", "-O", "dts", dtb], text=True)
ph_vals = [int(x, 16) for x in re.findall(r"phandle = <0x([0-9a-f]+)>;", dts)]
nxt = (max(ph_vals) if ph_vals else 0x200) + 1
def alloc():
    global nxt
    v = nxt; nxt += 1
    return v

def fdt(*a):
    subprocess.check_call(["fdtput", *a])

# 1. 确保 vreg_l18a (0.912V, QMP PLL 供电) 存在并获取 l9a/l18a phandle
m_l9a = re.search(r'regulator-name = "vreg_l9a";.*?phandle = <0x([0-9a-f]+)>;', dts, flags=re.S)
assert m_l9a, "Missing vreg_l9a phandle"
ph_l9a = int(m_l9a.group(1), 16)

m_l18a = re.search(r'regulator-name = "vreg_l18a";.*?phandle = <0x([0-9a-f]+)>;', dts, flags=re.S)
if m_l18a:
    ph_l18a = int(m_l18a.group(1), 16)
else:
    ph_l18a = alloc()
    l18 = "/soc@0/rsc@18200000/regulators-0/ldo18"
    fdt("-p", "-ts", dtb, l18, "regulator-name", "vreg_l18a")
    fdt("-p", "-t", "u", dtb, l18, "regulator-min-microvolt", "912000")
    fdt("-p", "-t", "u", dtb, l18, "regulator-max-microvolt", "920000")
    fdt("-p", "-t", "u", dtb, l18, "regulator-initial-mode", "3")
    fdt("-p", "-t", "x", dtb, l18, "phandle", f"{ph_l18a:x}")

# 2. 分配 DP Alt-Mode OF graph 端点 phandle
ph_tc_ss = alloc()
ph_ps_p0 = alloc()
ph_ps_p1 = alloc()
ph_qmp_out = alloc()
ph_qmp_dp_in = alloc()
ph_dp_out = alloc()

# 3. 启用 usb_1_qmpphy@88e8000 (DP + USB3 Combo PHY)
qmp = "/soc@0/phy@88e8000"
fdt("-p", "-ts", dtb, qmp, "status", "okay")
fdt("-p", "-t", "x", dtb, qmp, "vdda-phy-supply", f"{ph_l9a:x}")
fdt("-p", "-t", "x", dtb, qmp, "vdda-pll-supply", f"{ph_l18a:x}")
fdt("-p", dtb, qmp, "mode-switch")
fdt("-p", "-t", "x", dtb, f"{qmp}/ports/port@0/endpoint", "phandle", f"{ph_qmp_out:x}")
fdt("-p", "-t", "x", dtb, f"{qmp}/ports/port@0/endpoint", "remote-endpoint", f"{ph_ps_p1:x}")
fdt("-p", "-t", "x", dtb, f"{qmp}/ports/port@2/endpoint", "phandle", f"{ph_qmp_dp_in:x}")
fdt("-p", "-t", "x", dtb, f"{qmp}/ports/port@2/endpoint", "remote-endpoint", f"{ph_dp_out:x}")

# 4. 启用 mdss_dp@ae90000
dp = "/soc@0/display-subsystem@ae00000/displayport-controller@ae90000"
fdt("-p", "-ts", dtb, dp, "status", "okay")
fdt("-p", "-t", "x", dtb, f"{dp}/ports/port@1/endpoint", "phandle", f"{ph_dp_out:x}")
fdt("-p", "-t", "x", dtb, f"{dp}/ports/port@1/endpoint", "remote-endpoint", f"{ph_qmp_dp_in:x}")
fdt("-p", "-t", "u", dtb, f"{dp}/ports/port@1/endpoint", "data-lanes", "0", "1", "2", "3")

# 5. 在 i2c@a84000 (i2c-9) 下添加 Parade PS5169@28 DP Redriver
ps = "/soc@0/geniqup@ac0000/i2c@a84000/redriver@28"
fdt("-p", "-ts", dtb, ps, "compatible", "parade,ps5169")
fdt("-p", "-t", "x", dtb, ps, "reg", "28")
fdt("-p", dtb, ps, "orientation-switch")
fdt("-p", dtb, ps, "retimer-switch")
fdt("-p", "-t", "u", dtb, f"{ps}/ports", "#address-cells", "1")
fdt("-p", "-t", "u", dtb, f"{ps}/ports", "#size-cells", "0")
fdt("-p", "-t", "u", dtb, f"{ps}/ports/port@0", "reg", "0")
fdt("-p", "-t", "x", dtb, f"{ps}/ports/port@0/endpoint", "phandle", f"{ph_ps_p0:x}")
fdt("-p", "-t", "x", dtb, f"{ps}/ports/port@0/endpoint", "remote-endpoint", f"{ph_tc_ss:x}")
fdt("-p", "-t", "u", dtb, f"{ps}/ports/port@1", "reg", "1")
fdt("-p", "-t", "x", dtb, f"{ps}/ports/port@1/endpoint", "phandle", f"{ph_ps_p1:x}")
fdt("-p", "-t", "x", dtb, f"{ps}/ports/port@1/endpoint", "remote-endpoint", f"{ph_qmp_out:x}")

# 6. 在 PM8150B typec@1500/connector 添加 DisplayPort Alt-Mode 与 port@1 -> PS5169
tc_con = "/soc@0/spmi@c440000/pmic@2/typec@1500/connector"
fdt("-p", "-t", "hhx", dtb, f"{tc_con}/altmodes/displayport", "svid", "ff", "01")
fdt("-p", "-t", "x", dtb, f"{tc_con}/altmodes/displayport", "vdo", "00001c46")
fdt("-p", "-t", "u", dtb, f"{tc_con}/ports/port@1", "reg", "1")
fdt("-p", "-t", "x", dtb, f"{tc_con}/ports/port@1/endpoint", "phandle", f"{ph_tc_ss:x}")
fdt("-p", "-t", "x", dtb, f"{tc_con}/ports/port@1/endpoint", "remote-endpoint", f"{ph_ps_p0:x}")

print(f"DTB: enabled Type-C DP Alt-Mode (l9a=0x{ph_l9a:x}, l18a=0x{ph_l18a:x}, tc_ss=0x{ph_tc_ss:x} <-> ps5169 <-> qmp <-> mdss_dp)")
DPPY
fi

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
    "fs/fuse/fuse.ko",
    "drivers/hid/hid-multitouch.ko",
    "drivers/hid/i2c-hid/i2c-hid.ko",
    "drivers/hid/i2c-hid/i2c-hid-of.ko",
    "net/qrtr/qrtr-smd.ko",
    "drivers/misc/fastrpc.ko",
    "drivers/remoteproc/qcom_q6v5_pas.ko",
    "drivers/soc/qcom/pdr_interface.ko",
    "drivers/soc/qcom/apr.ko",
    "drivers/pinctrl/qcom/pinctrl-sm8250-lpass-lpi.ko",
    "sound/soc/qcom/qdsp6/q6core.ko",
    "sound/soc/qcom/qdsp6/q6afe.ko",
    "sound/soc/qcom/qdsp6/q6afe-dai.ko",
    "sound/soc/qcom/qdsp6/q6afe-clocks.ko",
    "sound/soc/qcom/qdsp6/q6adm.ko",
    "sound/soc/qcom/qdsp6/q6asm.ko",
    "sound/soc/qcom/qdsp6/q6asm-dai.ko",
    "sound/soc/qcom/qdsp6/q6routing.ko",
    "sound/soc/codecs/snd-soc-lpass-macro-common.ko",
    "sound/soc/codecs/snd-soc-lpass-va-macro.ko",
    "sound/soc/codecs/snd-soc-lpass-rx-macro.ko",
    "sound/soc/codecs/snd-soc-lpass-tx-macro.ko",
    "drivers/soundwire/soundwire-bus.ko",
    "drivers/soundwire/soundwire-qcom.ko",
    "sound/soc/codecs/snd-soc-wcd938x-sdw.ko",
    "sound/soc/codecs/snd-soc-wcd938x.ko",
    "sound/soc/qcom/snd-soc-qcom-sdw.ko",
    "sound/usb/snd-usb-audio.ko",
    "drivers/clk/qcom/camcc-sm8250.ko",
    "drivers/i2c/busses/i2c-qcom-cci.ko",
    "drivers/media/platform/qcom/camss/qcom-camss.ko",
    "drivers/media/v4l2-core/v4l2-cci.ko",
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
/dev/block/by-name/metadata /metadata ext4 noatime,nosuid,nodev wait,first_stage_mount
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

if [ -r /lib/modules/venus/modules.load ]; then
    while read -r m; do
        [ -n "$m" ] || continue
        "$bb" insmod "/lib/modules/venus/$m" 2>/dev/kmsg || log "WARN insmod venus/$m"
    done < /lib/modules/venus/modules.load
fi

# 4. Wait briefly for Wi-Fi phy0 and ADSP/SLPI remoteprocs to reach running before SwitchRoot
wrem=80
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
    if ! "$bb" usleep 100000 2>/dev/null; then
        "$bb" sleep 1
    fi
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

if [ "$ENABLE_VENUS" = "1" ]; then
    VENUS_MODULE_LIST="$OUT_DIR/work/venus.modules.load"
    : > "$VENUS_MODULE_LIST"
    {
        echo "dir /lib/modules/venus 0755 0 0"
        echo "file /lib/modules/venus/modules.load $VENUS_MODULE_LIST 0644 0 0"
        for module in \
            mc/mc.ko \
            v4l2-core/videodev.ko \
            common/videobuf2/videobuf2-common.ko \
            common/videobuf2/videobuf2-v4l2.ko \
            common/videobuf2/videobuf2-memops.ko \
            common/videobuf2/videobuf2-dma-contig.ko \
            v4l2-core/v4l2-mem2mem.ko \
            platform/qcom/venus/venus-core.ko \
            platform/qcom/venus/venus-dec.ko; do
            src="$KERNEL_OUT/drivers/media/$module"
            test -s "$src" || { echo "Missing Venus dependency: $src" >&2; exit 1; }
            echo "${module##*/}" >> "$VENUS_MODULE_LIST"
            echo "file /lib/modules/venus/${module##*/} $src 0644 0 0"
        done

        if ! grep -Fxq 'dir /lib/firmware/qcom 0755 0 0' "$OUT_DIR/work/ramdisk.files"; then
            echo "dir /lib/firmware/qcom 0755 0 0"
        fi
        venus_fw_dir="/lib/firmware/${VENUS_FW_NAME%/*}"
        echo "dir $venus_fw_dir 0755 0 0"
        for fw in venus.mdt venus.b{02..10} venus.b19; do
            test -s "$VENUS_FW/$fw" || { echo "Missing Venus firmware: $VENUS_FW/$fw" >&2; exit 1; }
            echo "file $venus_fw_dir/$fw $VENUS_FW/$fw 0644 0 0"
        done
    } >> "$OUT_DIR/work/ramdisk.files"
fi

"$GEN_INIT_CPIO" -t 0 "$OUT_DIR/work/ramdisk.files" | gzip -n -9 > "$OUT_DIR/work/ramdisk-ufs.cpio.gz"

echo "[5/6] 封装普通 boot_a.img（Android boot header v2, <= 96 MiB）"
CMDLINE="console=ttyMSM0,115200n8 rdinit=/init raid=noautodetect clk_ignore_unused panic=10 lsm=landlock,lockdown,yama,loadpin,safesetid,selinux,ipe,bpf androidboot.hardware=tb371fc androidboot.fstab_suffix=tb371fc androidboot.boot_devices=soc@0/1d84000.ufshc androidboot.usbcontroller=a600000.usb androidboot.slot_suffix=_a androidboot.selinux=permissive androidboot.verifiedbootstate=orange qcom_wdt.arm_at_probe=1 watchdog.open_timeout=1120 firmware_class.path=/vendor/firmware"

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
/dev/block/by-name/metadata /metadata ext4 noatime,nosuid,nodev wait,first_stage_mount
/dev/block/by-name/userdata /data f2fs noatime,nosuid,nodev,discard latemount,wait,fileencryption=aes-256-xts:aes-256-cts:v2,metadata_encryption=aes-256-xts,keydirectory=/metadata/vold/tb371fc/metadata_encryption
/devices/platform/soc@0/a6f8800.usb* auto auto defaults voldmanaged=usbotg:auto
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

    # 移除与主线 fastrpc 不兼容的原厂 sscrpcd/adsprpcd/cdsprpcd、重复的 vendor.pd_mapper 及每秒崩溃刷屏的 qvrd/sxrd
    for old_rc in "$UFS_VENDOR_TREE/etc/init/"*.rc "$UFS_VENDOR_TREE/etc/init/hw/"*.rc; do
        [ -f "$old_rc" ] || continue
        if grep -qE '/vendor/bin/(sscrpcd|adsprpcd|cdsprpcd)' "$old_rc"; then
            sed -i '/^[[:space:]]*service[[:space:]]\+vendor\.\(sensors\|adsprpcd\|adsprpcd_audiopd\|cdsprpcd\)[[:space:]]/,/^[[:space:]]*$/s/^/# /' "$old_rc"
        fi
        if grep -qE '^[[:space:]]*service[[:space:]]+vendor\.pd_mapper[[:space:]]' "$old_rc"; then
            sed -i '/^[[:space:]]*service[[:space:]]\+vendor\.pd_mapper[[:space:]]/,/^[[:space:]]*$/s/^/# /' "$old_rc"
        fi
    done
    rm -f "$UFS_VENDOR_TREE/etc/init/qvrd_vndr.rc" \
          "$UFS_VENDOR_TREE/etc/init/sxrd.rc" \
          "$UFS_VENDOR_TREE/etc/init/ims_rtp_daemon.rc" \
          "$UFS_VENDOR_TREE/etc/init/android.hardware.drm@1.1-service.wfdhdcp.rc" \
          "$UFS_VENDOR_TREE/etc/init/vendor.qti.qspmhal@1.0-service.rc" \
          "$UFS_VENDOR_TREE/etc/init/vendor.qti.hardware.dsp@1.0-service.rc"

    # 实验性指纹和硬件 Gatekeeper 持久化。未完成冷启动验收，入口处暂禁构建此分支。
    if [ "$ENABLE_FINGERPRINT" = "1" ] && [ -f "$FP_SRC/tb371fc_qseecom_compat.ko" ] && [ -f "$FP_SRC/sg.ko" ] && [ -f "$FP_SRC/tb371fc_goodix_fp.ko" ] && [ -f "$FP_SRC/tb371fc_km64_hmac_init" ]; then
        mkdir -p "$UFS_VENDOR_TREE/lib/modules" "$UFS_VENDOR_TREE/bin" "$UFS_VENDOR_TREE/etc/init" "$UFS_VENDOR_TREE/etc/vintf/manifest"
        install -m 0644 "$FP_SRC/tb371fc_qseecom_compat.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_qseecom_compat.ko"
        install -m 0644 "$FP_SRC/sg.ko" "$UFS_VENDOR_TREE/lib/modules/sg.ko"
        install -m 0644 "$FP_SRC/tb371fc_goodix_fp.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_goodix_fp.ko"
        install -m 0755 "$FP_SRC/tb371fc_km64_hmac_init" "$UFS_VENDOR_TREE/bin/tb371fc_km64_hmac_init"

        # 移除抢占指纹接口的高通超声波 qfp-daemon 与软件假 Gatekeeper APEX
        rm -f "$UFS_VENDOR_TREE/etc/init/init_qfp_daemon.rc" \
              "$UFS_VENDOR_TREE/apex/com.android.hardware.gatekeeper.nonsecure.apex"

        # 注册原厂高通硬件 Gatekeeper HIDL 1.0（与 QTEE keymaster64/goodixfp 共享硬件 HMAC 令牌）
        cat > "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.gatekeeper@1.0-service-qti.xml" <<'GKXML'
<manifest version="1.0" type="device">
    <hal format="hidl">
        <name>android.hardware.gatekeeper</name>
        <transport>hwbinder</transport>
        <version>1.0</version>
        <interface>
            <name>IGatekeeper</name>
            <instance>default</instance>
        </interface>
    </hal>
</manifest>
GKXML
        chmod 0644 "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.gatekeeper@1.0-service-qti.xml"

        cat > "$UFS_VENDOR_TREE/etc/init/android.hardware.gatekeeper@1.0-service-qti.rc" <<'GKRC'
service vendor.gatekeeper-1-0 /vendor/bin/hw/android.hardware.gatekeeper@1.0-service-qti
    class hal
    user system
    group system drmrpc
    disabled
GKRC
        chmod 0644 "$UFS_VENDOR_TREE/etc/init/android.hardware.gatekeeper@1.0-service-qti.rc"

        FPS_RC="$UFS_VENDOR_TREE/etc/init/$FP_HAL_NAME.rc"
        # Reuse stock service metadata when the baseline hid fingerprint.
        # Do not silently build an image that starts a non-existent HAL.
        grep -Fxq "service vendor.fps_hal /vendor/bin/hw/$FP_HAL_NAME" "$FP_VENDOR_TEMPLATE/etc/init/$FP_HAL_NAME.rc"
        install -m 0644 "$FP_VENDOR_TEMPLATE/etc/init/$FP_HAL_NAME.rc" "$FPS_RC"
        install -m 0644 "$FP_VENDOR_TEMPLATE/etc/vintf/manifest/$FP_HAL_NAME.xml" "$UFS_VENDOR_TREE/etc/vintf/manifest/$FP_HAL_NAME.xml"
        rm -f "$UFS_VENDOR_TREE/etc/permissions/tb371fc-no-fingerprint.xml"
        AUTOCONFIG="$UFS_VENDOR_TREE/bin/tb371fc-autoconfig.sh"
        if [ -f "$AUTOCONFIG" ]; then
            sed -i -E '/^[[:space:]]+(apply|verify)_fingerprint[[:space:]]*$/d' "$AUTOCONFIG"
        fi
        if ! grep -qE '^[[:space:]]*disabled[[:space:]]*$' "$FPS_RC"; then
            printf '\n    disabled\n' >> "$FPS_RC"
        fi

        cat > "$UFS_VENDOR_TREE/bin/tb371fc_fp_early.sh" <<'FPEARLY'
#!/system/bin/sh
set +e
export PATH=/system/bin:/vendor/bin:/sbin
mkdir -p /data/vendor/tzstorage /data/vendor/goodix/gf_data
chmod 0770 /data/vendor/tzstorage /data/vendor/goodix /data/vendor/goodix/gf_data
chown -R system:system /data/vendor/tzstorage /data/vendor/goodix

# 保留现行 FRP 路由（如 loop48）的同时，构造含 ufshc 名称的别名目录满足 librpmb.so 的 readlink 判定与 ssd 访问
ORIG_FRP="$(readlink -f /dev/block/bootdevice/by-name/frp 2>/dev/null || true)"
mkdir -p /dev/block/tb371fc-ufshc/by-name
chmod 0755 /dev/block/tb371fc-ufshc /dev/block/tb371fc-ufshc/by-name
for f in /dev/block/platform/soc@0/1d84000.ufshc/by-name/*; do
    [ -e "$f" ] || continue
    bn="$(basename "$f")"
    ln -sfn "$(readlink -f "$f")" "/dev/block/tb371fc-ufshc/by-name/$bn"
done
if [ -n "$ORIG_FRP" ] && [ -b "$ORIG_FRP" ]; then
    ln -sfn "$ORIG_FRP" /dev/block/tb371fc-ufshc/by-name/frp
else
    FRP_DEV="$(readlink -f /dev/block/tb371fc-ufshc/by-name/frp 2>/dev/null || true)"
    if [ -n "$FRP_DEV" ] && [ -b "$FRP_DEV" ]; then
        chown system:system "$FRP_DEV" 2>/dev/null || true
        chmod 0660 "$FRP_DEV" 2>/dev/null || true
    fi
fi
if [ -d /dev/block/bootdevice ] && [ ! -L /dev/block/bootdevice ]; then
    rm -rf /dev/block/bootdevice
fi
ln -sfn /dev/block/tb371fc-ufshc /dev/block/bootdevice

# 只读挂载机内 modem_a 分区到 /vendor/firmware_mnt（提供 goodixfp.mdt 等原厂签名 TA 固件）
if ! grep -q ' /vendor/firmware_mnt ' /proc/mounts 2>/dev/null; then
    mount -t vfat -o ro,shortname=lower,uid=1000,gid=1000,dmask=227,fmask=337 /dev/block/by-name/modem_a /vendor/firmware_mnt 2>/dev/null || true
fi

if ! lsmod | grep -q '^tb371fc_qseecom_compat '; then
    insmod /vendor/lib/modules/tb371fc_qseecom_compat.ko
fi
if ! lsmod | grep -q '^sg '; then
    insmod /vendor/lib/modules/sg.ko
fi
if ! lsmod | grep -q '^tb371fc_goodix_fp '; then
    insmod /vendor/lib/modules/tb371fc_goodix_fp.ko
fi

sleep 1
chmod 0666 /dev/sg* 2>/dev/null || true
if [ -c /dev/goodix_fp ]; then
    chown system:system /dev/goodix_fp
    chmod 0660 /dev/goodix_fp
fi

setprop vendor.gatekeeper.disable_spu true
fp_qsee_marker=/dev/.tb371fc_fp_qsee_ready_pid
rm -f "$fp_qsee_marker" || exit 1

qsee_pid_now() {
    pidof qseecomd 2>/dev/null || true
}

wait_qsee_ready() {
    tries=0
    while [ "$tries" -lt 10 ]; do
        qsee_pid="$(qsee_pid_now)"
        case "$qsee_pid" in
            ''|*[!0-9]*) ;;
            *)
                if [ "$(getprop vendor.sys.listeners.registered)" = "true" ]; then
                    return 0
                fi
                ;;
        esac
        tries=$((tries + 1))
        [ "$tries" -lt 10 ] || break
        sleep 1
    done
    return 1
}

# qseecomd owns the listener-ready property. A true property with no process
# may be stale; do not treat it as readiness for a newly launched daemon.
qsee_launch_ok=1
if [ -z "$(qsee_pid_now)" ]; then
    if [ "$(getprop vendor.sys.listeners.registered)" = "true" ]; then
        qsee_launch_ok=0
    else
        start vendor.tb371fc_qseecomd
    fi
fi
if [ "$qsee_launch_ok" = 1 ] && wait_qsee_ready; then
    if LD_LIBRARY_PATH=/system/lib64:/vendor/lib64:/apex/com.android.vndk.v30/lib64 timeout 12 /vendor/bin/tb371fc_km64_hmac_init >/dev/null 2>&1 &&
        [ "$(qsee_pid_now)" = "$qsee_pid" ] &&
        [ "$(getprop vendor.sys.listeners.registered)" = "true" ]; then
        (umask 077; printf '%s\n' "$qsee_pid" > "$fp_qsee_marker") || rm -f "$fp_qsee_marker"
    else
        echo TB371FC_FP_HMAC_NOT_READY >/dev/kmsg
    fi
else
    echo TB371FC_FP_QSEE_NOT_READY >/dev/kmsg
fi

# Preserve the existing Gatekeeper start behavior. Only the experimental
# fingerprint service is gated on real QSEE and HMAC readiness.
start vendor.gatekeeper-1-0
if [ -s "$fp_qsee_marker" ]; then
    start vendor.fps_hal
else
    exit 1
fi
FPEARLY
        chmod 0755 "$UFS_VENDOR_TREE/bin/tb371fc_fp_early.sh"

        cat > "$UFS_VENDOR_TREE/bin/tb371fc_fp_bringup.sh" <<'FPSH'
#!/system/bin/sh
set +e
export PATH=/system/bin:/vendor/bin:/sbin
# 开机完成后仅做兜底检查，若已在 early-boot 正常拉起则不重启 fps_hal（避免打断 FingerprintService）
if [ -c /dev/goodix_fp ]; then
    chown system:system /dev/goodix_fp
    chmod 0660 /dev/goodix_fp
fi
chmod 0666 /dev/sg* 2>/dev/null || true
if [ "$(getprop init.svc.vendor.gatekeeper-1-0)" != "running" ]; then
    start vendor.gatekeeper-1-0
fi
if [ "$(getprop init.svc.vendor.fps_hal)" != "running" ]; then
    ready_pid="$(cat /dev/.tb371fc_fp_qsee_ready_pid 2>/dev/null || true)"
    case "$ready_pid" in
        ''|*[!0-9]*) exit 0 ;;
    esac
    if [ "$(pidof qseecomd 2>/dev/null || true)" = "$ready_pid" ] &&
        [ "$(getprop vendor.sys.listeners.registered)" = "true" ]; then
        start vendor.fps_hal
    fi
fi
# 无 GPS 平板兜底：若 Vanilla GSI 未注册 network 定位提供者，则自动启用 network provider 满足蓝牙配对 App（如欢律）的定位检测
if [ -f /vendor/etc/tb371fc-enable-mock-network-provider ] && ! dumpsys location 2>/dev/null | grep -q 'network provider'; then
    appops set 0 android:mock_location allow 2>/dev/null || true
    cmd location providers add-test-provider network --requiresNetwork 2>/dev/null || true
    cmd location providers set-test-provider-enabled network true 2>/dev/null || true
fi
FPSH
        chmod 0755 "$UFS_VENDOR_TREE/bin/tb371fc_fp_bringup.sh"

        cat > "$UFS_VENDOR_TREE/etc/init/init.tb371fc.fingerprint.rc" <<'FPRC'
service vendor.tb371fc_qseecomd /vendor/bin/qseecomd
    class core
    user root
    group root system drmrpc
    seclabel u:r:init:s0
    disabled

service vendor.tb371fc_fp_bringup /system/bin/sh /vendor/bin/tb371fc_fp_bringup.sh
    class late_start
    user root
    group root system drmrpc
    seclabel u:r:init:s0
    oneshot
    disabled

on early-boot
    exec - root root -- /system/bin/sh /vendor/bin/tb371fc_fp_early.sh

on property:sys.boot_completed=1
    start vendor.tb371fc_fp_bringup
FPRC
        chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.fingerprint.rc"
        echo "FP: installed qseecom_compat.ko + sg.ko + goodix_fp.ko + km64_hmac_init + QTI gatekeeper + boot_completed bringup"
    else
        rm -f "$UFS_VENDOR_TREE/etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc" \
              "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml"
    fi

    # 延后 sensors-hal-2-0-multihal 至 on boot（晚于 on fs 的 persist/hexagonrpcd 与 on early-boot 的 chown，早于 system_server）
    SENSORS_RC="$UFS_VENDOR_TREE/etc/init/android.hardware.sensors@2.0-service-multihal.rc"
    if [ -f "$SENSORS_RC" ] && ! grep -qE '^[[:space:]]*disabled[[:space:]]*$' "$SENSORS_RC"; then
        printf '\n    disabled\n' >> "$SENSORS_RC"
    fi

    # 部署霍尔合盖息屏桥接服务（SLPI bu52053nvx -> /dev/uinput SW_LID）
    HALL_BIN="$WORK/sensors/hall-lid/tb371fc-hall-lid"
    if [ -x "$HALL_BIN" ]; then
        cp -a "$HALL_BIN" "$UFS_VENDOR_TREE/bin/tb371fc-hall-lid"
        chown 0:0 "$UFS_VENDOR_TREE/bin/tb371fc-hall-lid"
        chmod 0755 "$UFS_VENDOR_TREE/bin/tb371fc-hall-lid"
    fi

    HEX_BIN="$WORK/sensors/hexagonrpcd"
    if [ ! -x "$HEX_BIN" ] || ! grep -qa "Could not rename" "$HEX_BIN" 2>/dev/null; then
        if [ -d "${HEXAGONRPC_SRC:-/var/tmp/tb371fc-hexagonrpc-src}/.git" ] || [ -d "$WORK/sensors/hexagonrpc-src/.git" ]; then
            echo "Building writable hexagonrpcd (0001+0002) via tools/sensors/build-hexagonrpcd.sh..."
            mkdir -p "$(dirname "$HEX_BIN")"
            HEXAGONRPC_SRC="${HEXAGONRPC_SRC:-$( [ -d "$WORK/sensors/hexagonrpc-src/.git" ] && echo "$WORK/sensors/hexagonrpc-src" || echo /var/tmp/tb371fc-hexagonrpc-src )}" \
                KERNEL_SRC="$KERNEL_SRC" \
                bash "$REPO/tools/sensors/build-hexagonrpcd.sh" "$HEX_BIN"
        elif [ -x "$HEX_BIN" ]; then
            echo "ERROR: $HEX_BIN lacks 0002 writable-registry support; rebuild with: KERNEL_SRC=$KERNEL_SRC bash $REPO/tools/sensors/build-hexagonrpcd.sh $HEX_BIN" >&2
            exit 2
        fi
    fi
    if [ -x "$HEX_BIN" ]; then
        cp -a "$HEX_BIN" "$UFS_VENDOR_TREE/bin/hexagonrpcd"
        chown 0:0 "$UFS_VENDOR_TREE/bin/hexagonrpcd"
        chmod 0755 "$UFS_VENDOR_TREE/bin/hexagonrpcd"
        mkdir -p "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/sensors" \
                 "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/socinfo" \
                 "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/acdb" \
                 "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/dsp/sdsp"
        ln -sfn /vendor/etc/sensors/config "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/sensors/config"
        ln -sfn /dev/sns_reg_rw "$UFS_VENDOR_TREE/etc/hexagonrpcd-root/sensors/registry"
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
    mkdir /mnt/vendor 0755 root root
    mkdir /mnt/vendor/persist 0771 root system
    wait /dev/block/platform/soc@0/1d84000.ufshc/by-name/persist 5
    mount ext4 /dev/block/platform/soc@0/1d84000.ufshc/by-name/persist /mnt/vendor/persist ro noatime nosuid nodev
    mkdir /dev/sns_reg_rw 0775 root system
    mkdir /dev/sns_reg_rw/registry 0775 root system
    exec u:r:su:s0 root root -- /vendor/bin/sh -c 'if [ -x /vendor/bin/toybox_vendor ]; then /vendor/bin/toybox_vendor cp -a /mnt/vendor/persist/sensors/registry/. /dev/sns_reg_rw/; else /system/bin/cp -a /mnt/vendor/persist/sensors/registry/. /dev/sns_reg_rw/; fi'
    start vendor.tb371fc_pd_mapper
    wait /dev/fastrpc-sdsp 5
    start vendor.tb371fc_hexagonrpcd_sdsp

on post-fs-data
    copy /vendor/bin/tb371fc-hall-lid /data/misc/tb371fc-hall-lid
    chmod 0755 /data/misc/tb371fc-hall-lid

on boot
    start vendor.sensors.qti
    start vendor.sensors-hal-2-0-multihal

on property:sys.boot_completed=1
    start vendor.tb371fc_hall_lid

service vendor.tb371fc_pd_mapper /vendor/bin/pd-mapper
    user root
    group root system
    disabled

service vendor.tb371fc_hexagonrpcd_sdsp /vendor/bin/hexagonrpcd -f /dev/fastrpc-sdsp -d sdsp -s -R /vendor/etc/hexagonrpcd-root
    user root
    group root system
    disabled

service vendor.tb371fc_hall_lid /data/misc/tb371fc-hall-lid
    class main
    user root
    group root system input
    setenv TB371FC_HALL_INVERT 1
    disabled
ADSPRC
    chown 0:0 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.adsp.rc"
    chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.adsp.rc"
fi

# 持久化集成 Venus 硬件视频解码（AIDL V4L2 Codec2：AVC + HEVC）
if [ "$ENABLE_VENUS" = "1" ] && [ -d "$CODEC2_ROOT" ]; then
    # 1. 投放 Venus 运行态固件支持 SSR 恢复
    if [ -d "$VENUS_FW" ]; then
        mkdir -p "$UFS_VENDOR_TREE/firmware/qcom/tb371fc"
        cp -a "$VENUS_FW"/venus.mdt "$VENUS_FW"/venus.b{02..10} "$VENUS_FW"/venus.b19 \
            "$UFS_VENDOR_TREE/firmware/qcom/tb371fc/" 2>/dev/null || true
        chown -R 0:0 "$UFS_VENDOR_TREE/firmware/qcom/tb371fc"
        chmod 0644 "$UFS_VENDOR_TREE/firmware/qcom/tb371fc/"* 2>/dev/null || true
    fi

    # 2. 在 /vendor/etc/media_codecs_c2.xml 移除不可用的 QTI/OMX 编解码器声明；仅在 ENABLE_C2_V4L2=1 时注册 c2.v4l2.avc/hevc.decoder
    if [ -f "$UFS_VENDOR_TREE/etc/media_codecs_c2.xml" ]; then
        ENABLE_C2_V4L2="${ENABLE_C2_V4L2:-0}" python3 - "$UFS_VENDOR_TREE/etc/media_codecs_c2.xml" <<'C2XMLPY'
import os, re, sys
p = sys.argv[1]
enable_v4l2 = os.environ.get("ENABLE_C2_V4L2", "0") == "1"
s = open(p, "r", encoding="utf-8").read()
# 移除无法在主线 Venus 上启动的 QTI AVC/HEVC 解码器与闭源 QTI/OMX 视频编码器声明，避免系统优先选中它们导致播放/录像失败
for name in (
    "c2.qti.avc.decoder", "c2.qti.avc.decoder.secure",
    "c2.qti.hevc.decoder", "c2.qti.hevc.decoder.secure",
    "c2.qti.avc.encoder", "c2.qti.hevc.encoder", "c2.qti.hevc.encoder.cq",
    "c2.qti.heic.encoder", "c2.qti.vp8.encoder",
    "OMX.qcom.video.encoder.avc", "OMX.qcom.video.encoder.hevc",
    "OMX.qcom.video.encoder.hevc.cq", "OMX.qcom.video.encoder.heic",
    "OMX.qcom.video.encoder.vp8",
    "c2.v4l2.avc.decoder", "c2.v4l2.hevc.decoder",
):
    s = re.sub(r'<MediaCodec\s+name="' + re.escape(name) + r'"[\s\S]*?</MediaCodec>\s*', '', s)
if enable_v4l2 and 'c2.v4l2.avc.decoder' not in s:
    v4l2_xml = """        <MediaCodec name="c2.v4l2.avc.decoder" type="video/avc">
            <Limit name="size" min="128x128" max="3840x2160" />
            <Limit name="alignment" value="2x2" />
            <Limit name="block-size" value="16x16" />
            <Limit name="bitrate" range="1-120000000" />
            <Limit name="frame-rate" range="1-120" />
            <Limit name="concurrent-instances" max="8" />
            <Feature name="adaptive-playback" />
        </MediaCodec>
        <MediaCodec name="c2.v4l2.hevc.decoder" type="video/hevc">
            <Limit name="size" min="128x128" max="3840x2160" />
            <Limit name="alignment" value="2x2" />
            <Limit name="block-size" value="16x16" />
            <Limit name="bitrate" range="1-120000000" />
            <Limit name="frame-rate" range="1-120" />
            <Limit name="concurrent-instances" max="8" />
            <Feature name="adaptive-playback" />
        </MediaCodec>
    </Decoders>"""
    s = s.replace("</Decoders>", v4l2_xml, 1)
open(p, "w", encoding="utf-8").write(s)
print(f"Patched media_codecs_c2.xml (enable_v4l2={enable_v4l2})")
C2XMLPY
    fi

    if [ "${ENABLE_C2_V4L2:-0}" = "1" ]; then
        # 3. 部署 AIDL V4L2 Codec2 服务与已验证的 HEVC + fix4 组件库（不污染 /vendor/lib64）
        C2_DIR="$UFS_VENDOR_TREE/tb371fc-c2-v4l2"
        rm -rf "$C2_DIR"
        mkdir -p "$C2_DIR"
        cp -a "$CODEC2_ROOT/bin" "$CODEC2_ROOT/etc" "$CODEC2_ROOT/lib64" "$C2_DIR/"
        rm -f "$C2_DIR/lib64/libstagefright_foundation.so"
        if [ -f "$CODEC2_ROOT/lib64/libv4l2_codec2_common-hevc.so" ]; then
            cp -a "$CODEC2_ROOT/lib64/libv4l2_codec2_common-hevc.so" "$C2_DIR/lib64/libv4l2_codec2_common.so"
        fi
        if [ -f "$CODEC2_COMPONENTS" ]; then
            cp -a "$CODEC2_COMPONENTS" "$C2_DIR/lib64/libv4l2_codec2_components.so"
        fi
        chown -R 0:0 "$C2_DIR"
        chmod 0755 "$C2_DIR/bin/hw/android.hardware.media.c2-service-v4l2"

        # 4. 投放独立 VINTF 声明片段（声明 AIDL android.hardware.media.c2.IComponentStore/v4l2）
        mkdir -p "$UFS_VENDOR_TREE/etc/vintf/manifest"
        cat > "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.media.c2-v4l2.xml" <<'C2VINTF'
<manifest version="1.0" type="device">
    <hal format="aidl">
        <name>android.hardware.media.c2</name>
        <version>1</version>
        <fqname>IComponentStore/v4l2</fqname>
    </hal>
</manifest>
C2VINTF
        chown 0:0 "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.media.c2-v4l2.xml"
        chmod 0644 "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.media.c2-v4l2.xml"

        # 5. 投放冷启动 init 服务脚本
        cat > "$UFS_VENDOR_TREE/etc/init/init.tb371fc.video.rc" <<'VIDEORC'
on post-fs-data
    chmod 0666 /dev/video0
    chmod 0666 /dev/video14
    mkdir /apex/com.android.hardware.media.c2.v4l2 0755 root root
    mount none /vendor/tb371fc-c2-v4l2 /apex/com.android.hardware.media.c2.v4l2 bind rec
    copy /vendor/tb371fc-c2-v4l2/bin/hw/android.hardware.media.c2-service-v4l2 /data/misc/tb371fc-c2-v4l2-service
    chmod 0755 /data/misc/tb371fc-c2-v4l2-service
    setprop media.c2.hal.selection aidl
    setprop debug.stagefright.ccodec 4
    start vendor.tb371fc_c2_v4l2

on boot
    chmod 0666 /dev/video0
    chmod 0666 /dev/video14
    start vendor.tb371fc_c2_v4l2

service vendor.tb371fc_c2_v4l2 /data/misc/tb371fc-c2-v4l2-service
    class hal
    user root
    group root system media camera drmrpc
    setenv LD_LIBRARY_PATH /system/lib64:/vendor/lib64:/apex/com.android.hardware.media.c2.v4l2/lib64
    setenv MESA_GLSL_CACHE_DISABLE 1
    disabled
VIDEORC
        chown 0:0 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.video.rc"
        chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.video.rc"
    else
        rm -rf "$UFS_VENDOR_TREE/tb371fc-c2-v4l2" \
               "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.media.c2-v4l2.xml" \
               "$UFS_VENDOR_TREE/etc/init/init.tb371fc.video.rc"
        echo "VIDEO: ENABLE_C2_V4L2=0 -> disabled c2.v4l2 HAL, routing playback to 64-bit c2.android.* + CrOS Gralloc0"
    fi
fi

# 持久化集成四扬声器（4x TFA9894 QS 功放 + TB371FCFirstTFA 声卡 + 32 位 ARM Android Audio HAL）
if [ "$ENABLE_QS_AUDIO" = "1" ] && [ -f "$ADSP_FW/tfa98xx_QS.cnt" ] && \
   [ -f "$QS_AUDIO_DIR/tfa-src/sound/soc/codecs/tfa98xx-downstream/snd-soc-tfa98xx.ko" ] && \
   [ -f "$QS_AUDIO_DIR/card-mod/tb371fc_firstcard_listen.ko" ] && \
   [ -f "$QS_AUDIO_DIR/hal/audio.primary.kona.so" ]; then
    printf '%s  %s\n' "$QS_CNT_SHA256" "$ADSP_FW/tfa98xx_QS.cnt" | sha256sum -c -
    mkdir -p "$UFS_VENDOR_TREE/firmware" "$UFS_VENDOR_TREE/lib/modules" "$UFS_VENDOR_TREE/lib/hw"
    cp -a "$ADSP_FW/tfa98xx_QS.cnt" "$UFS_VENDOR_TREE/firmware/tfa98xx_QS.cnt"
    chown 0:0 "$UFS_VENDOR_TREE/firmware/tfa98xx_QS.cnt"
    chmod 0644 "$UFS_VENDOR_TREE/firmware/tfa98xx_QS.cnt"

    cp -a "$QS_AUDIO_DIR/tfa-src/sound/soc/codecs/tfa98xx-downstream/snd-soc-tfa98xx.ko" "$UFS_VENDOR_TREE/lib/modules/snd-soc-tfa98xx.ko"
    cp -a "$QS_AUDIO_DIR/card-mod/tb371fc_firstcard_listen.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_firstcard_listen.ko"
    chown 0:0 "$UFS_VENDOR_TREE/lib/modules/snd-soc-tfa98xx.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_firstcard_listen.ko"
    chmod 0644 "$UFS_VENDOR_TREE/lib/modules/snd-soc-tfa98xx.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_firstcard_listen.ko"

    cp -a "$QS_AUDIO_DIR/hal/audio.primary.kona.so" "$UFS_VENDOR_TREE/lib/hw/audio.primary.kona.so"
    chown 0:0 "$UFS_VENDOR_TREE/lib/hw/audio.primary.kona.so"
    chmod 0644 "$UFS_VENDOR_TREE/lib/hw/audio.primary.kona.so"
    # 移除旧 tb371fc-planA-boot.sh 中把 stub audio.primary.default.so bind mount 到 audio.primary.kona.so 的遗留行
    if [ -f "$UFS_VENDOR_TREE/bin/tb371fc-planA-boot.sh" ]; then
        sed -i '/audio\.primary\.kona\.so/d' "$UFS_VENDOR_TREE/bin/tb371fc-planA-boot.sh"
    fi

    cat > "$UFS_VENDOR_TREE/etc/init/init.tb371fc.audio.rc" <<'AUDIORC'
on property:sys.boot_completed=1
    insmod /vendor/lib/modules/snd-soc-tfa98xx.ko fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1
    insmod /vendor/lib/modules/tb371fc_firstcard_listen.ko qs_group=1 permit_test_pcm=1 android_media=1
AUDIORC
    chown 0:0 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.audio.rc"
    chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.audio.rc"
    echo "VENDOR: integrated four-QS TFA9894 drivers, firmware, 32-bit Audio HAL, and cold-boot rc"
fi

# 持久化集成原生后摄（S5K4H7 内核模块 + 64 位 Android Camera HAL camera.qcom.so + ro.hardware.camera=qcom）
CAMERA_SRC_DIR="${CAMERA_SRC_DIR:-$WORK/camera-src}"
CAMERA_HAL_DIR="${CAMERA_HAL_DIR:-$WORK/camera-hal-src}"
if [ "${ENABLE_REAR_CAMERA:-1}" = "1" ] && \
   [ -f "$CAMERA_SRC_DIR/s5k4h7.ko" ] && \
   [ -f "$CAMERA_HAL_DIR/camera.qcom.so" ]; then
    mkdir -p "$UFS_VENDOR_TREE/lib/modules" "$UFS_VENDOR_TREE/lib64/hw" "$UFS_VENDOR_TREE/etc/init"
    cp -a "$CAMERA_SRC_DIR/s5k4h7.ko" "$UFS_VENDOR_TREE/lib/modules/s5k4h7.ko"
    chown 0:0 "$UFS_VENDOR_TREE/lib/modules/s5k4h7.ko"
    chmod 0644 "$UFS_VENDOR_TREE/lib/modules/s5k4h7.ko"
    if [ -f "$CAMERA_SRC_DIR/tb371fc_gt9772.ko" ]; then
        cp -a "$CAMERA_SRC_DIR/tb371fc_gt9772.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_gt9772.ko"
        chown 0:0 "$UFS_VENDOR_TREE/lib/modules/tb371fc_gt9772.ko"
        chmod 0644 "$UFS_VENDOR_TREE/lib/modules/tb371fc_gt9772.ko"
    fi
    if [ "${ENABLE_FRONT_CAMERA:-1}" = "1" ] && [ -f "$CAMERA_SRC_DIR/hi1339_raw.ko" ]; then
        cp -a "$CAMERA_SRC_DIR/hi1339_raw.ko" "$UFS_VENDOR_TREE/lib/modules/hi1339_raw.ko"
        chown 0:0 "$UFS_VENDOR_TREE/lib/modules/hi1339_raw.ko"
        chmod 0644 "$UFS_VENDOR_TREE/lib/modules/hi1339_raw.ko"
    fi
    for fm in led-class-flash.ko leds-qcom-flash.ko; do
        if [ -f "$CAMERA_SRC_DIR/$fm" ]; then
            cp -a "$CAMERA_SRC_DIR/$fm" "$UFS_VENDOR_TREE/lib/modules/$fm"
            chown 0:0 "$UFS_VENDOR_TREE/lib/modules/$fm"
            chmod 0644 "$UFS_VENDOR_TREE/lib/modules/$fm"
        fi
    done

    # 同步移除 media_codecs*.xml 中无法在主线 6.18 上运行的闭源 OMX.qcom.video.encoder.*，让相机录像自动使用 c2.android.avc.encoder
    for mxml in "$UFS_VENDOR_TREE/etc/media_codecs.xml" "$UFS_VENDOR_TREE/etc/media_codecs_kona.xml" "$UFS_VENDOR_TREE/etc/media_codecs_kona_vendor.xml"; do
        if [ -f "$mxml" ]; then
            python3 - "$mxml" <<'OMXPY'
import re, sys
p = sys.argv[1]
s = open(p, "r", encoding="utf-8").read()
s = re.sub(r'<MediaCodec\s+name="OMX\.qcom\.video\.encoder\.[^"]*"[\s\S]*?</MediaCodec>\s*', '', s)
open(p, "w", encoding="utf-8").write(s)
OMXPY
        fi
    done

    cp -a "$CAMERA_HAL_DIR/camera.qcom.so" "$UFS_VENDOR_TREE/lib64/hw/camera.qcom.so"
    chown 0:0 "$UFS_VENDOR_TREE/lib64/hw/camera.qcom.so"
    chmod 0644 "$UFS_VENDOR_TREE/lib64/hw/camera.qcom.so"

    # 仅在禁用前摄时移除 front feature；启用前摄 HI1339 时保留以支持 Aperture 双摄切换
    if [ "${ENABLE_FRONT_CAMERA:-1}" != "1" ] && [ -f "$UFS_VENDOR_TREE/etc/permissions/android.hardware.camera.front.xml" ]; then
        rm -f "$UFS_VENDOR_TREE/etc/permissions/android.hardware.camera.front.xml"
    fi

    # 移除 4.19 闭源 ION qdgralloc（allocator@4.0 / mapper@3.0-4.0-impl-qti-display）和 32 位旧 omx@1.0-service：
    # 主线 6.18 统一走 64 位 minigbm（AIDL IAllocator + mapper@5.0/minigbm）与 64 位 media.swcodec InputSurface，
    # 彻底解决录像 GraphicBufferSource 分配失败(-12)、相册播放 YUV420 视频 SurfaceFlinger SIGABRT 软重启及 qdgralloc 刷屏
    rm -f \
        "$UFS_VENDOR_TREE/etc/init/vendor.qti.hardware.display.allocator-service.rc" \
        "$UFS_VENDOR_TREE/etc/vintf/manifest/vendor.qti.hardware.display.allocator-service.xml" \
        "$UFS_VENDOR_TREE/etc/vintf/manifest/android.hardware.graphics.mapper-impl-qti-display.xml" \
        "$UFS_VENDOR_TREE/lib64/hw/android.hardware.graphics.mapper@3.0-impl-qti-display.so" \
        "$UFS_VENDOR_TREE/lib64/hw/android.hardware.graphics.mapper@4.0-impl-qti-display.so" \
        "$UFS_VENDOR_TREE/lib/hw/android.hardware.graphics.mapper@3.0-impl-qti-display.so" \
        "$UFS_VENDOR_TREE/lib/hw/android.hardware.graphics.mapper@4.0-impl-qti-display.so" \
        "$UFS_VENDOR_TREE/etc/init/android.hardware.media.omx@1.0-service.rc" \
        "$UFS_VENDOR_TREE/etc/init/vendor.qti.media.c2@1.0-service.rc" \
        "$UFS_VENDOR_TREE/etc/vintf/manifest/c2_manifest_vendor.xml" \
        "$UFS_VENDOR_TREE/lib64/hw/vulkan.adreno.so" \
        "$UFS_VENDOR_TREE/lib/hw/vulkan.adreno.so" \
        "$UFS_VENDOR_TREE/etc/permissions/android.hardware.vulkan.compute-0.xml" \
        "$UFS_VENDOR_TREE/etc/permissions/android.hardware.vulkan.level-1.xml" \
        "$UFS_VENDOR_TREE/etc/permissions/android.hardware.vulkan.version-1_1.xml" \
        "$UFS_VENDOR_TREE/etc/permissions/android.software.vulkan.deqp.level.xml"

    # 修复 Type-C 数字耳机与蓝牙 A2DP 耳机无声音：
    # 1) 将 USB Device/Headset 从 primary 移出，交由 usb_audio_policy_configuration.xml -> audio.usb.default.so
    # 2) 将 BT A2DP 从 primary 移出，交由 /system/etc/sysbta_audio_policy_configuration.xml -> audio.sysbta.default.so
    if [ -f "$UFS_VENDOR_TREE/etc/audio_policy_configuration.xml" ] && \
       [ -f "$UFS_VENDOR_TREE/etc/usb_audio_policy_configuration.xml" ]; then
        python3 - "$UFS_VENDOR_TREE/etc/audio_policy_configuration.xml" <<'USBAUDIOPY'
import re, sys, xml.etree.ElementTree as ET
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
# 1. 移除 primary 中的 USB Device/Headset 与 BT A2DP devicePort（兼容自闭合与含 profile 子元素两种写法）及专用 route
s = re.sub(r'\s*<devicePort\s+tagName="USB (?:Device|Headset) (?:Out|In)"[^>]*/>', '', s)
s = re.sub(r'\s*<devicePort\s+tagName="USB (?:Device|Headset) (?:Out|In)"[^>]*>[\s\S]*?</devicePort>', '', s)
s = re.sub(r'\s*<devicePort\s+tagName="BT A2DP (?:Out|Headphones|Speaker)"[^>]*/>', '', s)
s = re.sub(r'\s*<devicePort\s+tagName="BT A2DP (?:Out|Headphones|Speaker)"[^>]*>[\s\S]*?</devicePort>', '', s)
s = re.sub(r'\s*<route\s+type="mix"\s+sink="USB (?:Device|Headset) Out"[\s\S]*?/>', '', s)
s = re.sub(r'\s*<route\s+type="mix"\s+sink="BT A2DP (?:Out|Headphones|Speaker)"[\s\S]*?/>', '', s)
s = re.sub(r'\s*<route\s+type="mix"\s+sink="(?:usb_surround_sound|hifi_input)"[\s\S]*?/>', '', s)
# 2. 清理其余 primary route sources 中残留的 USB Device/Headset In
def clean_sources(m):
    items = [x.strip() for x in m.group(1).split(",") if x.strip() not in ("USB Device In", "USB Headset In")]
    return 'sources="' + ",".join(items) + '"'
s = re.sub(r'sources="([^"]*USB (?:Device|Headset) In[^"]*)"', clean_sources, s)
# 3. 将简版 <module name="usb">...</module> 替换为完整的 usb_audio_policy_configuration.xml include
s = re.sub(
    r'<module\s+name="usb"[\s\S]*?</module>',
    '<xi:include href="/vendor/etc/usb_audio_policy_configuration.xml"/>',
    s,
    count=1,
)
# 4. 将旧 <module name="a2dp"> 与 bluetooth_qti_hearing_aid 替换为 Android 16 系统蓝牙音频 HAL (sysbta)
s = re.sub(
    r'<module\s+name="a2dp"[\s\S]*?</module>',
    '<xi:include href="/system/etc/sysbta_audio_policy_configuration.xml"/>',
    s,
    count=1,
)
s = re.sub(r'\s*<xi:include\s+href="/vendor/etc/bluetooth_qti_hearing_aid_audio_policy_configuration\.xml"\s*/>', '', s)
# 校验 XML 语法合法性
ET.fromstring(s)
open(p, "w", encoding="utf-8").write(s)
print("AUDIO: routed USB-C audio to audio.usb.default.so and BT A2DP/HearingAid to sysbta")
USBAUDIOPY
    fi

    # 替换 4.19 闭源 gralloc.kona.so 为自研 CrOS Gralloc0 perform() shim：
    # 让 Mesa u_gralloc_cros_api 直接解析 minigbm cros_gralloc_handle，原生支持 YUV420 (NV12/YV12) 视频缓冲导入
    CROS_GRALLOC_SHIM="${CROS_GRALLOC_SHIM:-/hy-tmp/ack-61865-planA/gfx/gralloc.kona.cros-shim.so}"
    if [ -f "$CROS_GRALLOC_SHIM" ]; then
        install -m 0644 "$CROS_GRALLOC_SHIM" "$UFS_VENDOR_TREE/lib64/hw/gralloc.kona.so"
        echo "GFX: installed CrOS Gralloc0 shim -> /vendor/lib64/hw/gralloc.kona.so"
    fi

    # 同步从 /vendor/etc/vintf/manifest.xml 移除 android.hardware.media.omx 声明，
    # 避免 mediaserver 启动时永久阻塞等待 IOmxStore/default 导致 MediaCodecList / EncoderProfiles 为空
    if [ -f "$UFS_VENDOR_TREE/etc/vintf/manifest.xml" ]; then
        python3 - "$UFS_VENDOR_TREE/etc/vintf/manifest.xml" <<'PY'
import re, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
s2 = re.sub(r"\s*<hal\b[^>]*>(?:(?!</hal>).)*?<name>android\.hardware\.media\.omx</name>(?:(?!</hal>).)*?</hal>", "", s, flags=re.S)
if s2 != s:
    open(p, "w", encoding="utf-8").write(s2)
    print("VINTF: removed android.hardware.media.omx from", p)
PY
    fi

    if [ -f "$UFS_VENDOR_TREE/build.prop" ]; then
        sed -i '/^ro\.hardware\.vulkan=/d;/^ro\.hardware\.camera=/d;/^debug\.tb371fc\.camera\.rgb_preview=/d;/^debug\.stagefright\.c2inputsurface=/d;/^debug\.stagefright\.ccodec=/d;/^media\.c2\.hal\.selection=/d;/^ro\.surface_flinger\.use_content_detection_for_refresh_rate=/d;/^ro\.surface_flinger\.set_idle_timer_ms=/d;/^ro\.surface_flinger\.set_touch_timer_ms=/d;/^ro\.surface_flinger\.set_display_power_timer_ms=/d' "$UFS_VENDOR_TREE/build.prop"
        echo "ro.hardware.camera=qcom" >> "$UFS_VENDOR_TREE/build.prop"
        echo "debug.tb371fc.camera.rgb_preview=1" >> "$UFS_VENDOR_TREE/build.prop"
        echo "media.c2.hal.selection=aidl" >> "$UFS_VENDOR_TREE/build.prop"
        echo "debug.stagefright.ccodec=4" >> "$UFS_VENDOR_TREE/build.prop"
        echo "debug.stagefright.c2inputsurface=-1" >> "$UFS_VENDOR_TREE/build.prop"
        echo "ro.surface_flinger.use_content_detection_for_refresh_rate=false" >> "$UFS_VENDOR_TREE/build.prop"
        echo "ro.surface_flinger.set_idle_timer_ms=0" >> "$UFS_VENDOR_TREE/build.prop"
        echo "ro.surface_flinger.set_touch_timer_ms=0" >> "$UFS_VENDOR_TREE/build.prop"
        echo "ro.surface_flinger.set_display_power_timer_ms=0" >> "$UFS_VENDOR_TREE/build.prop"
        sed -i '/^vendor\.audio\.feature\.a2dp_offload\.enable=/d;/^persist\.vendor\.qcom\.bluetooth\.enable\.splita2dp=/d' "$UFS_VENDOR_TREE/build.prop"
        echo "vendor.audio.feature.a2dp_offload.enable=false" >> "$UFS_VENDOR_TREE/build.prop"
        echo "persist.vendor.qcom.bluetooth.enable.splita2dp=false" >> "$UFS_VENDOR_TREE/build.prop"
    fi

    cat > "$UFS_VENDOR_TREE/etc/init/init.tb371fc.camera.rc" <<'CAMRC'
on early-boot
    insmod /vendor/lib/modules/s5k4h7.ko
    insmod /vendor/lib/modules/tb371fc_gt9772.ko
    insmod /vendor/lib/modules/hi1339_raw.ko
    insmod /vendor/lib/modules/led-class-flash.ko
    insmod /vendor/lib/modules/leds-qcom-flash.ko
    chown cameraserver camera /sys/class/leds/white:flash/brightness
    chmod 0664 /sys/class/leds/white:flash/brightness
    setprop debug.tb371fc.camera.rgb_preview 1
CAMRC
    chown 0:0 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.camera.rc"
    chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.camera.rc"

    # 为 vendor.camera-provider-2-4 注入 LD_PRELOAD=/vendor/lib64/hw/camera.qcom.so
    # 使 selective_import_init.cpp 劫持 HandleImporter::importBuffer 接管 minigbm cros_gralloc_handle，避免 qdgralloc 拒帧导致黑屏
    CAM_RC="$UFS_VENDOR_TREE/etc/init/android.hardware.camera.provider@2.4-service_64.rc"
    if [ -f "$CAM_RC" ] && ! grep -q "LD_PRELOAD /vendor/lib64/hw/camera.qcom.so" "$CAM_RC"; then
        sed -i '/^service vendor\.camera-provider-2-4 /a\    setenv LD_PRELOAD /vendor/lib64/hw/camera.qcom.so' "$CAM_RC"
    fi
    echo "VENDOR: integrated native rear S5K4H7 camera module, 64-bit camera.qcom.so HAL, LD_PRELOAD, and cold-boot rc"
fi

# 持久化集成 SMB1396 35W PPS 电荷泵与 CTN730 磁吸手写笔无线充内核模块
EXTRA_MODS_DIR="${EXTRA_MODS_DIR:-$WORK/extra-modules}"
mkdir -p "$UFS_VENDOR_TREE/lib/modules" "$UFS_VENDOR_TREE/etc/init"
if [ -f "$EXTRA_MODS_DIR/tb371fc_smb1396_pps.ko" ] || [ -f "$EXTRA_MODS_DIR/tb371fc_ctn730.ko" ]; then
    {
        echo "on boot"
        if [ -f "$EXTRA_MODS_DIR/tb371fc_smb1396_pps.ko" ]; then
            cp -a "$EXTRA_MODS_DIR/tb371fc_smb1396_pps.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_smb1396_pps.ko"
            chown 0:0 "$UFS_VENDOR_TREE/lib/modules/tb371fc_smb1396_pps.ko"
            chmod 0644 "$UFS_VENDOR_TREE/lib/modules/tb371fc_smb1396_pps.ko"
            echo "    insmod /vendor/lib/modules/tb371fc_smb1396_pps.ko"
        fi
        if [ -f "$EXTRA_MODS_DIR/tb371fc_ctn730.ko" ]; then
            cp -a "$EXTRA_MODS_DIR/tb371fc_ctn730.ko" "$UFS_VENDOR_TREE/lib/modules/tb371fc_ctn730.ko"
            chown 0:0 "$UFS_VENDOR_TREE/lib/modules/tb371fc_ctn730.ko"
            chmod 0644 "$UFS_VENDOR_TREE/lib/modules/tb371fc_ctn730.ko"
            echo "    insmod /vendor/lib/modules/tb371fc_ctn730.ko"
        fi
    } > "$UFS_VENDOR_TREE/etc/init/init.tb371fc.power.rc"
    chown 0:0 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.power.rc"
    chmod 0644 "$UFS_VENDOR_TREE/etc/init/init.tb371fc.power.rc"
    echo "VENDOR: integrated SMB1396 PPS charge-pump and CTN730 stylus WLC modules"
fi

if [ "$ENABLE_MOCK_NETWORK_PROVIDER" = "1" ]; then
    install -m 0644 /dev/null "$UFS_VENDOR_TREE/etc/tb371fc-enable-mock-network-provider"
else
    rm -f "$UFS_VENDOR_TREE/etc/tb371fc-enable-mock-network-provider"
fi
mkfs.erofs -zlz4hc -T 1230768000 --mount-point=/vendor "$OUT_DIR/transfer/vendor-ufs.raw" "$UFS_VENDOR_TREE"
rm -rf "$UFS_VENDOR_TREE"
(cd "$OUT_DIR/transfer" && sha256sum boot_a.img dtbo_a.img vendor-ufs.raw > SHA256SUMS)
else
echo "[6/6] SKIP_VENDOR=1，跳过 vendor-ufs.raw 重打"
(cd "$OUT_DIR/transfer" && sha256sum boot_a.img dtbo_a.img > SHA256SUMS)
fi
cat "$OUT_DIR/transfer/SHA256SUMS"
mkdir -p "$WORK/ufs-pack"
ln -sfn "$OUT_DIR" "$WORK/ufs-pack/latest"
echo "UFS_PACK_DONE=$OUT_DIR"
