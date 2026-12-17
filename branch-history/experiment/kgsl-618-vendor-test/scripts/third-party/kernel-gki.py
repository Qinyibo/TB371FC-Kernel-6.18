#!/usr/bin/env python3
"""GKI-style build for TB371FC, modelled on Lenovo TB321 (kirby).

TB321 的实现形式（联想官方固件产物结构）:
  boot        : GKI Image（无平台驱动，无设备驱动）
  vendor_boot : vendor_ramdisk/lib/modules —— 平台必需模块（clk/pinctrl/icc/smmu/ufs/spmi/rpmh）
  vendor_dlkm : 设备驱动（msm_drm/触控/音频/相机/Wi-Fi/BT/充电）
  system_dlkm : AOSP 通用模块（zram/ppp/usb-net/bt 栈）

TB371FC 分区不可改（无 vendor_dlkm / system_dlkm），因此落地为两段:
  boot_a      : GKI Image + DTB
  vendor_boot : vendor_ramdisk/lib/modules  <- 平台必需模块（first-stage）
  vendor 分区 : /vendor/lib/modules         <- 设备驱动 + 通用模块

用法:
  kernel-gki.py build   <source> <output> <clang_bin> <firmware> [--jobs N] [--fragment F]
  kernel-gki.py package <output> <dest_root> [--kernel-release REL]
  kernel-gki.py check   <source>
"""

import argparse
import fnmatch
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "third-party"))
import kernel  # noqa: E402  复用 fetch/apply_series/check_source

GKI_DEFCONFIG = "tb371fc_android_defconfig"

# ---------------------------------------------------------------------------
# first-stage：挂载 /system、/vendor 之前必须存在的平台模块。
# 依据两处权威来源对齐：
#   1) 联想 TB321 vendor_ramdisk/modules.load（99 条）
#   2) 高通 SM8750 modules-lists/modules.list.msm.seraph（124 条，6.12）
# 原则：宁可多放 —— 多放的只占 ramdisk 空间，少一个就可能起不来。
# ---------------------------------------------------------------------------
FIRST_STAGE_PATTERNS = [
    # 内存管理 / IOMMU / 安全
    "arm-smmu*.ko", "arm_smmu*.ko", "arm_smmu_pmu.ko", "io-pgtable*.ko", "iommu-*.ko",
    "qcom_iommu_util.ko", "qcom_iommu_debug.ko", "secure_buffer.ko",
    "qcom_tzmem.ko", "mem_buf*.ko", "msm_dma_iommu_mapping.ko", "qcom_dma_heaps.ko",
    # 时钟
    "clk-qcom*.ko", "clk-*8250*.ko", "clk-dummy.ko", "clk-rpmh.ko",
    "gcc-*8250*.ko", "dispcc-*8250*.ko", "gpucc-*8250*.ko",
    "camcc-*8250*.ko", "videocc-*8250*.ko", "tcsrcc-*8250*.ko", "debugcc-*8250*.ko",
    # 引脚 / 中断 / 互连
    "pinctrl-msm.ko", "pinctrl-sm8250.ko", "pinctrl-spmi-*.ko",
    "icc-*.ko", "qnoc-sm8250.ko", "interconnect-*.ko",
    # RPMh / SMEM / 平台信息 / 电源域
    "qcom_rpmh.ko", "qcom-rpmh-regulator.ko", "rpmh-regulator.ko", "cmd-db.ko", "smem.ko", "socinfo.ko",
    "qcom-ipcc.ko", "qcom_aoss.ko", "qcom-pdc.ko", "qcom_hwspinlock.ko",
    "qcom_command_db.ko", "qcom_llcc.ko", "llcc-qcom.ko", "qcom_tsens.ko",
    # 6.x 把 rpmhpd/rpmpd 挪到 drivers/pmdomain/qcom/，产物名不再带 qcom_ 前缀；
    # gcc/dispcc/ufs 的 probe 都要先拿到 CX/MX 电源域，必须在 first-stage
    "qcom_rpmhpd.ko", "rpmhpd.ko", "rpmpd.ko", "qcom_pd_mapper.ko", "qcom_apcs_ipc.ko", "qcom-scm.ko",
    "qcom_scmi_vendor.ko", "qcom_scmi_client.ko", "qcom-pmu-lib.ko", "qcom_llcc_pmu.ko",
    # CPU 频率 / 电源
    "qcom-cpufreq-hw.ko", "cpufreq-*.ko", "qcom_cpucp.ko", "qcom-dcvs.ko", "dcvs_fp.ko",
    "qcom_cpuss_sleep_stats.ko",
    # 存储（TB371FC 是 UFS，TB321 同）
    "ufs-qcom.ko", "ufs_qcom.ko", "phy-qcom-qmp-ufs*.ko", "phy-qcom-ufs*.ko",
    "cqhci.ko", "sdhci-msm.ko", "ufshcd-crypto-qti.ko", "crypto-qti.ko",
    "qcom_ice.ko", "nvmem_qfprom.ko", "nvmem_qcom-spmi-sdam.ko",
    # SPMI / PMIC / 电源键 / RTC
    "spmi-*.ko", "qcom-spmi-*.ko", "regmap-spmi.ko", "pmic_glink.ko", "qcom-pon.ko",
    "pm8941-pwrkey.ko", "pmic-pon-log.ko", "rtc-pm8xxx.ko", "qcom-reboot-reason.ko",
    "qcom-dload-mode.ko",
    # USB（充电与 ADB 都要早期可用）
    "dwc3-msm.ko", "phy-msm-ssusb-qmp.ko", "phy-qcom-qmp-usb.ko",
    # TB371FC 的 USB3/DP 口在 dts 里是 sm8250-qmp-usb3-dp-phy，6.x 由 combo 驱动接管；
    # Type-C 走 pm8150b-typec（qcom_pmic_tcpm）与 pm8150b-vbus-reg
    "phy-qcom-qmp-combo.ko", "qcom_pmic_tcpm.ko", "typec.ko", "typec_displayport.ko",
    "qcom_usb_vbus-regulator.ko",
    "repeater*.ko", "usb_f_gsi.ko", "usb_f_qdss.ko",
    # remoteproc / glink / smp2p
    "qcom_q6v5*.ko", "qcom_glink*.ko", "qcom_smd*.ko", "glink*.ko",
    "mdt_loader.ko", "qcom_pil_info.ko", "rproc_qcom_common.ko",
    "qcom_sysmon.ko", "smp2p*.ko", "qrtr*.ko", "qmi_helpers.ko",
    # 看门狗 / minidump / 早期调试
    "qcom_wdt*.ko", "minidump.ko", "memory_dump_v2.ko", "boot_stats.ko",
    "dmesg_dumper.ko", "debug_symbol.ko", "gic_intr_routing.ko",
    "qcom_ipc_logging.ko", "msm_qmp.ko", "qcom-reboot-mode.ko",
    # 调度底座
    "sched-walt.ko", "hung_task_enh.ko",
    # 其它平台底座
    "pwm-qcom.ko", "pwm-qti-lpg.ko", "crm*.ko", "mem-prot.ko",
]

# first-stage 里要剔除的跨平台噪音（白名单通配会误伤）
FIRST_STAGE_EXCLUDE = [
    "spmi-mtk-pmif.ko",     # MediaTek SPMI
    "spmi-mtk-*.ko",
    "arm_smmuv3_pmu.ko",    # SMMU PMU，非启动必需
    "qrtr-tun.ko",          # 用户态测试隧道
    "qcom_q6v5_mss.ko",     # Modem，TB371FC 不控 modem
]

# 电源域（genpd）与 interconnect 在设备树里用 phandle 连接，不是符号依赖，
# depmod 的拓扑序看不到这层关系。gcc/dispcc/ufs 的 probe 必须排在 rpmhpd 之后，
# 否则只能靠 EPROBE_DEFER 重试，早期控制台与 UFS 会白白多等一轮。
PLATFORM_ORDER = [
    "cmd-db.ko", "smem.ko", "socinfo.ko", "qcom_rpmh.ko", "qcom_rpmhpd.ko", "rpmhpd.ko",
    "rpmpd.ko", "clk-rpmh.ko", "qcom-rpmh-regulator.ko", "qcom-smd-regulator.ko",
    "icc-rpmh.ko", "icc-bcm-voter.ko", "icc-clk.ko", "qnoc-sm8250.ko",
    "clk-qcom.ko", "gcc-sm8250.ko", "dispcc-sm8250.ko", "camcc-sm8250.ko",
    "videocc-sm8250.ko", "gpucc-sm8250.ko",
    "pinctrl-msm.ko", "pinctrl-sm8250.ko", "arm_smmu.ko", "qcom_ice.ko",
    "phy-qcom-qmp-ufs.ko", "ufs-qcom.ko",
]

# ---------------------------------------------------------------------------
# 设备驱动根模块：TB371FC 特有 + 外设。依赖由 depmod 闭包自动补。
# ---------------------------------------------------------------------------
VENDOR_ROOT_MODULES = [
    "msm.ko",                          # DRM/MSM 显示 + GPU
    "panel-boe-tv101wum-nl6.ko",       # BOE 10.95" 面板
    "panel-novatek-nt36523.ko",        # 天马面板
    "tb371fc-ktz8866.ko",              # 背光 KTZ8866
    "nt36523_ts.ko",                   # 触摸 NT36523
    "tb371fc_qseecom_compat.ko",       # QSEECom 兼容层
    "tb371fc_goodix_fp.ko",            # 指纹
    "venus-core.ko",                   # Venus 视频
    "venus-dec.ko",
    "venus-enc.ko",
    "qcom-camss.ko",                   # 相机
    "s5k4h7.ko",
    "hi1339-raw.ko",
    "tb371fc_gt9772.ko",
    "snd-soc-tfa98xx.ko",              # 音频功放
    "apr.ko",                          # APR/QMI 音频总线
    "q6core.ko",                       # AudioReach DSP 核心
    "q6afe.ko",
    "q6asm.ko",
    "q6adm.ko",
    "q6routing.ko",
    "mm8013.ko",                       # 电量计
    "tb371fc_smb1396_pps.ko",          # 充电 SMB1396
    "tb371fc_ctn730.ko",               # 主动笔 CTN730
    "btqca.ko",                        # 蓝牙
    "ath11k.ko",                       # Wi-Fi QCA6390
    "ath11k_ahb.ko",
    "ath11k_pci.ko",
    # dts 里还有这些节点，缺了对应功能直接不可用：
    "snd-soc-sm8250.ko",               # 声卡机驱动（qcom,soundwire-v1.5.1 + wcd9380）
    "soundwire-qcom.ko",
    "snd-soc-wcd938x-sdw.ko",
    "i2c-qcom-cci.ko",                 # 相机 CCI（qcom,sm8250-cci）
    "qcom_battmgr.ko",                 # PMIC glink 电量/充电状态
    "qcom-refgen-regulator.ko",        # PCIe 参考时钟，Wi-Fi 走 PCIe
    "qcom-rng.ko",                     # qcom,prng-ee
]

REQUIRED_CONFIG = {
    "CONFIG_MODULES": "y",
    "CONFIG_DRM_MSM": "m",
    "CONFIG_DRM": "y",
    # TB321 形式：平台核心必须可加载
    "CONFIG_ARM_SMMU": "m",
    "CONFIG_COMMON_CLK_QCOM": "m",
    "CONFIG_PINCTRL_MSM": "m",
    "CONFIG_QCOM_RPMH": "m",
    "CONFIG_QCOM_SMEM": "m",
    "CONFIG_SCSI_UFS_QCOM": "m",
    "CONFIG_SPMI_MSM_PMIC_ARB": "m",
    # Android 运行时必需（docs/PORTING/93 审计结论）
    "CONFIG_BOOT_CONFIG": "y",
    "CONFIG_PM_WAKELOCKS": "y",
    "CONFIG_PM_USERSPACE_AUTOSLEEP": "y",
    "CONFIG_ARMV8_DEPRECATED": "y",
    "CONFIG_SWP_EMULATION": "y",
    "CONFIG_NF_TABLES": "y",
    "CONFIG_IP_NF_TARGET_MASQUERADE": "y",
    "CONFIG_NETFILTER_XT_MATCH_STATE": "y",
    "CONFIG_NETFILTER_XT_TARGET_MARK": "y",
    "CONFIG_NET_SCH_HTB": "y",
    "CONFIG_PPP": "y",
    "CONFIG_SCSI_UFS_CRYPTO": "y",
    "CONFIG_HARDENED_USERCOPY": "y",
    "CONFIG_RANDOMIZE_BASE": "y",
    # 4.19→6.18 迁移丢失项（docs/PORTING/93 第 10 节）：
    # SELinux 靠 LSM 串启用，串里少了 selinux 会静默失效、开机卡 logo。
    "CONFIG_DEFAULT_SECURITY_SELINUX": "y",
    "CONFIG_LSM": '"landlock,yama,loadpin,safesetid,selinux,bpf"',
    "CONFIG_BPF_LSM": "y",
    "CONFIG_SECURITY_LANDLOCK": "y",
    # SCHED_WALT/SCHED_TUNE 已移除，uclamp 是唯一的性能档位通道
    "CONFIG_UCLAMP_TASK": "y",
    # ION 已移除，CMA heap 是相机/显示/解码的分配来源
    "CONFIG_DMABUF_HEAPS_CMA": "y",
    "CONFIG_LRU_GEN": "y",
    "CONFIG_FORTIFY_SOURCE": "y",
    # 与 4.19 用户空间布局一致
    "CONFIG_ARM64_VA_BITS": "39",
}


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def config_map(config_path):
    result = {}
    for line in config_path.read_text().splitlines():
        match = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$", line)
        if match:
            result[match.group(1)] = match.group(2)
    return result


def merge_fragment(source, output, fragment, env):
    """把设备片段写成 defconfig 文件后重新 make <defconfig>。

    不能用 merge_config.sh + olddefconfig：olddefconfig 不重新解析带
    prompt 条件的符号，defconfig 里的 =y 会被原样保留，导致
    PINCTRL_IPQ5018 / INTERCONNECT_QCOM_* 等 100 项非本平台驱动从 m 回退成 y，
    TB321 形式的模块化直接失效（见 docs/PORTING/93 第 6 节）。
    """
    base = source / "arch" / "arm64" / "configs" / GKI_DEFCONFIG
    if not base.exists():
        raise ValueError(f"defconfig not found: {base}")

    sets, unsets = {}, set()
    for raw in fragment.read_text().splitlines():
        line = raw.strip()
        if line.startswith("# CONFIG_") and line.endswith(" is not set"):
            unsets.add(line.split()[1])
            continue
        match = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$", line)
        if match:
            sets[match.group(1)] = match.group(2)

    lines, seen = [], set()
    for raw in base.read_text().splitlines():
        line = raw.strip()
        match = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=", line)
        unset = re.match(r"^# (CONFIG_[A-Za-z0-9_]+) is not set", line)
        key = match.group(1) if match else (unset.group(1) if unset else None)
        if key in sets:
            lines.append(f"{key}={sets[key]}")
            seen.add(key)
        elif key in unsets:
            lines.append(f"# {key} is not set")
            seen.add(key)
        else:
            lines.append(raw)
    for key, value in sets.items():
        if key not in seen:
            lines.append(f"{key}={value}")
    for key in unsets - seen:
        lines.append(f"# {key} is not set")

    merged_name = "tb371fc_merged_defconfig"
    merged = source / "arch" / "arm64" / "configs" / merged_name
    merged.write_text("\n".join(lines) + "\n")
    make = ["make", "-C", str(source), f"O={output}", "ARCH=arm64", "LLVM=1", "LLVM_IAS=1"]
    try:
        run(*make, merged_name, env=env)
        run(*make, "olddefconfig", env=env)
    finally:
        merged.unlink(missing_ok=True)


def stage_firmware(firmware, output, manifest):
    """把 private-blobs 的扁平固件铺成 CONFIG_EXTRA_FIRMWARE 要求的目录结构。

    manifest 里的路径带 qcom/sm8250/lenovo/tb371fc/ 前缀，而 private-blobs/firmware
    把文件平铺在根目录。内核按 firmware_get() 的请求名拼路径，EXTRA_FIRMWARE_DIR 下
    的结构必须与请求名逐级一致，否则链接期就报 no rule to make target。
    """
    if not manifest.exists():
        return firmware
    wanted = []
    for line in manifest.read_text().splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and not line.lstrip().startswith("#"):
            wanted.append(parts[1].strip())
    staging = output / "firmware-staging"
    if staging.exists():
        shutil.rmtree(staging)
    for rel in wanted:
        target = staging / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        for candidate in (firmware / rel, firmware / Path(rel).name):
            if candidate.is_file():
                shutil.copy2(candidate, target)
                break
        else:
            raise ValueError(f"firmware missing: {rel} (looked under {firmware})")
    return staging


def build(source, output, clang_bin, firmware, jobs, fragment=None):
    if platform.system() != "Linux":
        raise ValueError("Kernel build requires a Linux host")
    kernel.check_source(source)
    output.mkdir(parents=True, exist_ok=True)
    manifest = ROOT / "docs/resources/embedded-firmware.sha256"
    firmware = stage_firmware(firmware, output, manifest)
    if manifest.exists():
        # a650_sqe.fw 的清单可能落后于 private-blobs 实际文件，只警告不阻断
        proc = subprocess.run(["sha256sum", "-c", str(manifest)], cwd=firmware,
                              capture_output=True, text=True)
        if proc.returncode != 0:
            print("WARNING: firmware manifest mismatch (continuing):\n" + proc.stdout,
                  file=sys.stderr)
    env = dict(os.environ, PATH=f"{clang_bin}:{os.environ['PATH']}")
    version = subprocess.check_output([clang_bin / "clang", "--version"], text=True)
    if "r596125" not in version:
        raise ValueError("Expected the pinned clang-r596125 toolchain")
    make = ["make", "-C", str(source), f"O={output}", "ARCH=arm64", "LLVM=1", "LLVM_IAS=1"]
    if fragment:
        merge_fragment(source, output, fragment, env)
    else:
        run(*make, GKI_DEFCONFIG, env=env)
    run(str(source / "scripts/config"), "--file", str(output / ".config"),
        "--set-str", "EXTRA_FIRMWARE_DIR", str(firmware))
    run(*make, "olddefconfig", env=env)
    config = config_map(output / ".config")
    missing = {s: (e, config.get(s)) for s, e in REQUIRED_CONFIG.items() if config.get(s) != e}
    if missing:
        detail = ", ".join(f"{s}={got!r} (want {want})" for s, (want, got) in missing.items())
        raise ValueError(f"config check failed: {detail}")
    run(*make, f"-j{jobs}", "Image", "modules", env=env)
    print(f"GKI Image: {output / 'arch/arm64/boot/Image'}")
    module_count = len(list(output.rglob("*.ko")))
    print(f"Modules:   {module_count}")


def kernel_release(output):
    release = output / "include/config/kernel.release"
    if release.exists():
        return release.read_text().strip()
    uname = output / "include/generated/utsrelease.h"
    match = re.search(r'"([^"]+)"', uname.read_text())
    if not match:
        raise ValueError("Cannot determine kernel release")
    return match.group(1)


def module_index(output):
    return {path.name: path for path in output.rglob("*.ko")}


def depmod_table(index, release, work):
    """在临时 root 上跑 depmod，拿到 name -> [deps] 与 load 顺序。"""
    base = work / ".depmod"
    if base.exists():
        shutil.rmtree(base)
    mods = base / "lib" / "modules" / release
    mods.mkdir(parents=True)
    for path in index.values():
        shutil.copy2(path, mods / path.name)
    run("depmod", "-b", str(base), release)
    deps = {}
    for line in (mods / "modules.dep").read_text().splitlines():
        path, _, dep_list = line.partition(":")
        deps[Path(path).name] = [Path(i.strip()).name for i in dep_list.split() if i.strip()]
    shutil.rmtree(base)
    return deps


def closure(roots, deps):
    seen, queue = set(roots), list(roots)
    while queue:
        name = queue.pop()
        for dep in deps.get(name, []):
            if dep not in seen:
                seen.add(dep)
                queue.append(dep)
    return seen


def load_order(names, deps, priority=()):
    names = list(dict.fromkeys(names))
    head = [n for n in priority if n in set(names)]
    tail = topo_order([n for n in names if n not in set(head)], deps)
    return head + tail


def topo_order(names, deps):
    """按依赖关系给出加载顺序：provider 先于 consumer。

    modules.load 是内核模块加载的唯一顺序依据，字母序会把 gcc-sm8250 排在 rpmhpd
    前面，只能靠 EPROBE_DEFER 兜底；这里直接排成拓扑序。
    """
    names = list(dict.fromkeys(names))
    pending = set(names)
    order = []
    while pending:
        ready = [n for n in names
                 if n in pending and not (set(deps.get(n, [])) & pending)]
        if not ready:            # 跨段依赖或成环，按名字兜底，避免死循环
            ready = sorted(pending)
        for name in ready:
            pending.discard(name)
            order.append(name)
    return order


def write_stage(staging, names, index, deps, load_order, strip=None):
    staging.mkdir(parents=True, exist_ok=True)
    for old in staging.glob("*.ko"):
        old.unlink()
    for name in sorted(names):
        shutil.copy2(index[name], staging / name)
        if strip:
            # 只去 .debug_*，保留 symtab；vermagic/符号版本不受影响
            run(strip, "--strip-debug", str(staging / name))
    (staging / "modules.load").write_text("\n".join(load_order) + "\n")
    lines = [f"{n}: {' '.join(deps.get(n, []))}" for n in sorted(names)]
    (staging / "modules.dep").write_text("\n".join(lines) + "\n")
    sums = [f"{hashlib.sha256((staging / p.name).read_bytes()).hexdigest()}  {p.name}"
            for p in sorted(staging.glob("*.ko"))]
    (staging / "SHA256SUMS").write_text("\n".join(sums) + "\n")


def package(output, dest_root, release=None):
    """产出两段：vendor_boot/lib/modules（first-stage）与 vendor/lib/modules。"""
    release = release or kernel_release(output)
    index = module_index(output)
    if not index:
        raise ValueError("No .ko files in output; run build first")
    deps = depmod_table(index, release, dest_root)

    # --- first-stage：按文件名白名单挑根，再取依赖闭包 ---
    fs_roots = sorted({n for n in index
                       if any(fnmatch.fnmatch(n, pat) for pat in FIRST_STAGE_PATTERNS)
                       and not any(fnmatch.fnmatch(n, pat) for pat in FIRST_STAGE_EXCLUDE)})
    fs_set = closure(fs_roots, deps)

    # --- vendor：设备根模块闭包，剔除已在 first-stage 的 ---
    vendor_roots = [n for n in VENDOR_ROOT_MODULES if n in index]
    missing = [n for n in VENDOR_ROOT_MODULES if n not in index]
    vendor_set = closure(vendor_roots, deps) - fs_set

    # 其余模块不进任何分区（对应 TB321/SM8750 的 vendor_blocklist：
    # 电视调谐器、测试模块、其它平台驱动等），只统计不打包。
    dropped = sorted(set(index) - fs_set - vendor_set)

    fs_stage = dest_root / "vendor_boot" / "lib" / "modules"
    vd_stage = dest_root / "vendor" / "lib" / "modules"
    strip = os.environ.get("LLVM_STRIP") or shutil.which("llvm-strip")
    if not strip:
        print("WARNING: llvm-strip not found; modules keep debug info and will be "
              "several times larger", file=sys.stderr)
    write_stage(fs_stage, fs_set, index, deps,
                load_order(fs_roots + sorted(fs_set - set(fs_roots)), deps, PLATFORM_ORDER),
                strip)
    write_stage(vd_stage, vendor_set, index, deps,
                load_order(vendor_roots + sorted(vendor_set - set(vendor_roots)), deps),
                strip)

    print(f"first-stage : {len(fs_set):3} modules -> {fs_stage}")
    print(f"vendor      : {len(vendor_set):3} modules -> {vd_stage}")
    print(f"dropped     : {len(dropped):3} modules (未使用的其它平台/测试驱动)")
    print(f"kernel release: {release}")
    for stage in (fs_stage, vd_stage):
        total = sum(p.stat().st_size for p in stage.glob("*.ko"))
        print(f"{stage.parent.parent.name:12} .ko 合计 {total / 1048576:.1f} MiB")
    if missing:
        print("Missing expected root modules:\n  " + "\n  ".join(missing), file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check").add_argument("source", type=Path)
    build_parser = sub.add_parser("build")
    for name in ("source", "output", "clang_bin", "firmware"):
        build_parser.add_argument(name, type=Path)
    build_parser.add_argument("--jobs", type=int, default=4)
    build_parser.add_argument("--fragment", type=Path,
                              help="设备片段，如 hardware/tb371fc/configs/vendor/tb371fc_GKI.config")
    pack_parser = sub.add_parser("package")
    pack_parser.add_argument("output", type=Path)
    pack_parser.add_argument("dest_root", type=Path)
    pack_parser.add_argument("--kernel-release")
    args = parser.parse_args()
    try:
        if args.command == "check":
            kernel.check_source(args.source.resolve())
            print(f"Verified patched tree {kernel.SERIES['release_tree']}")
        elif args.command == "build":
            if args.jobs < 1:
                raise ValueError("--jobs must be positive")
            build(args.source.resolve(), args.output.resolve(), args.clang_bin.resolve(),
                  args.firmware.resolve(), args.jobs,
                  args.fragment.resolve() if args.fragment else None)
        else:
            package(args.output.resolve(), args.dest_root.resolve(), args.kernel_release)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
