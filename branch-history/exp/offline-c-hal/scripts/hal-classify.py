#!/usr/bin/env python3
"""Classify every vendor init service into a boot-criticality tier.

Input : service-index.tsv produced by scripts/hal-service-index.sh
Output: markdown table on stdout, or a machine-readable tier TSV with --tsv.

Tiers
  T0  REQUIRED   direct member of the "reach the launcher" chain
  T1  KEEP       cheap / infrastructure / unknown blast radius, leave alone in round 1
  T2  ISOLATE    peripheral daemon with no VINTF declaration: safe to remove
  T3  ISOLATE*   peripheral HAL that *is* declared in VINTF: needs the matching
                 manifest/feature handling, otherwise the framework retries forever
  T4  DECIDE     needs a decision or more evidence before touching

The tier is a judgement about the Android boot path, not a statement about
whether the binary works. Evidence for each T0/T4 call is in HAL-INVENTORY.md.
"""
import argparse
import re
import sys

# ---------------------------------------------------------------- T0 required
T0 = {
    "vndservicemanager": "vendor servicemanager; every vendor HIDL/AIDL registration goes through it",
    "vendor.boot-hal-1-1": "IBootControl; update_verifier blocks zygote until boot_control answers",
    "vendor.keymint-default": "IKeyMintDevice; earlyBootEnded gate, keystore-backed system services",
    "health-hal-2-1": "IHealth; BatteryService/HealthService wait on it at boot",
    "vendor.power": "IPower; PowerManagerService owns the boot phase clock",
    "vendor.light-qti": "ILights; system_server PhotonicModulator throws FATAL when /sys/class/backlight is unreachable",
    "vendor.hwcomposer-3": "IComposer AIDL v4; SurfaceFlinger cannot compose without it",
    "vendor.graphics.allocator": "IAllocator (minigbm); every SurfaceFlinger buffer comes from it",
    "vendor.audio-hal": "IDevicesFactory; StartAudioService blocks system_server on IAudioPolicyService",
    "vendor.qrtr-ns": "qrtr transport; pd-mapper/per_mgr/ADSP audio routing depend on it",
    "vendor.pd_mapper": "PD map for ADSP/CDSP protection domains",
    "vendor.per_mgr": "pm-service; protection-domain QMI broker used by audio/sensors/charging",
    "vendor.per_proxy": "pm-proxy; started by init when vendor.per_mgr reports running",
}

# ---------------------------------------------------------------- T1 keep
T1 = {
    "vendor.sensors": "early_hal sscrpcd; started explicitly from init.target.rc on early-boot",
    "vendor.lowi": "core sscrpcd; shares the sensor lowi path",
    "vendor.rmt_storage": "core, shutdown critical: modem/NV storage hand-off",
    "vendor.tftp_server": "core; modem image transfer path, trivial footprint",
    "vendor.spdaemon": "core; secure processing daemon hand-off",
    "vendor.sec_nvm": "core; secure NV mirror, paired with spdaemon",
    "esepmdaemon": "core; eSE power sequencing, paired with the nfc stack",
    "vendor.qti-chg-policy-sh": "core; charging policy script, disabled by default",
    "thermal-engine": "main; thermal mitigation, removing it risks silent throttling/shutdown",
    "android.thermal-hal": "IThermal; paired with thermal-engine, cheap",
    "vendor.adsprpcd": "ADSP RPC; audio/effect path may need it",
    "vendor.adsprpcd_audiopd": "ADSP audio PD; same binary, separate PD",
    "vendor.cdsprpcd": "CDSP RPC; used by the camera/audio compute paths",
    "vendor.usb-hal-1-2": "IUsb; framework UsbService probes it during Phase 500",
    "vendor.memtrack-hal-1-0": "IMemtrack; trivial, framework probes it once",
    "vendor.atrace-hal-1-0": "IAtraceDevice; trivial, only used when tracing",
    "vendor.drm-clearkey-hal-1-3": "clear-key DRM; media stack baseline",
    "vendor.qti.hardware.display.allocator": "legacy QTI IAllocator; kept so the framework still finds an allocator if minigbm is deselected",
    "charger": "charger class; boot-mode fallback path",
}

# ---------------------------------------------------------------- T4 decide
T4 = {
    "boringssl_self_test32_vendor": "reboot_on_failure: a failed self-test triggers a reboot, so this is a candidate reset source (test-024 stopped near it)",
    "boringssl_self_test64_vendor": "reboot_on_failure: same reset hazard as the 32-bit variant",
    "vendor.dspservice": "IDspService; listed as a known crash source in the hand-off, no matching log in this worktree",
    "qspmhal": "IQspmhal; listed as a known crash source in the hand-off, no matching log in this worktree",
    "display_hal_service": "Lenovo display extension; may own panel brightness / DC dimming, overlap with KTZ8866 work is unresolved",
    "touchscreen_hal_service": "Lenovo touch extension; kernel evdev already feeds InputReader, so this is an extra, not a requirement",
    "tinnokeyboard": "magnetic-keyboard HAL; input is not on the display path",
    "vendor.mot.input-hal-1-1": "Motorola input HAL; same reasoning as tinno_keyboard",
    "vendor.sensors-hal-2-0-multihal": "ISensors; SensorService tolerates absence but SystemUI rotation/light sensors retry",
    "vendor.sensors.qti": "core sensors daemon; pairs with the sensors HAL",
    "vendor.qti.vibrator": "IVibrator; haptics only, but declared in VINTF",
    "sensorscal-hal-1-0": "ISensorsCalibrate; sensors factory calibration only",
    "display-color-hal-1-0": "QDCM colour service; observed exiting and restarting repeatedly in test-076 r2",
}

# ------------------------------------------------- T2: peripheral, no VINTF
T2_EXACT = {
    "wfdhdcphalservice", "wfdvndservice", "wifidisplayhalservice", "sxrd", "qvrd_vndr",
    "vendor.ssgtzd", "qcomsysd", "iop", "qmiproxy", "vendor.ss_ramdump", "vendor.ssr_setup",
    "qlogd", "diag_mdlog_start", "diag_mdlog_stop", "vendor.ssr_diag", "hwdiag",
    "vendor_flash_recovery", "qcom-c_core-sh", "qcom-c_main-sh", "qcom-sh", "qcom-post-boot",
    "qti_display_boot", "qti-media", "fm_dl", "nvram_cc", "ifaa_check", "port-bridge",
    "poweropt-service", "qfp-daemon", "vendor.ipacm-diag", "vendor.netmgrd", "vendor.cnd",
    "vendor.ims_rtp_daemon", "vendor.imsdatadaemon", "vendor.imsqmidaemon", "vendor.imsrcsservice",
    "vendor.dataadpl", "vendor.dataqti", "dpmQmiMgr", "vendor.qmipriod", "vendor.shsusrd",
    "vendor.tlocd", "ssgqmigd", "mlid", "loc_launcher", "qvop-daemon", "vendor.atfwd",
    "cnss-daemon", "vendor.cnss_diag", "vendor.qcc-trd", "profiler_daemon",
    "vendor.LKCore-dbg", "vendor.LKCore-rel", "qseeproxydaemon", "poweroffhandler",
    "vendor.power_off_alarm", "vendor.hbtp", "chre", "bugreport", "vendor.mutualex",
    "time_daemon", "vendor-sensor-sh", "ptt_socket_app", "ptt_ffbm", "wifi_ftmd",
    "nqnfcinfo", "fstman", "fstman_wlan0", "vendor.wifilearner", "hostapd", "hostapd_fst",
    "wpa_supplicant", "vendor.wigig_supplicant", "wigighalsvc", "wigignpt",
    "vendor.sensingdaemon", "battery_monitor", "vm_bms", "vendor.msm_irqbalance",
    "vendor.msm_irqbal_lb", "vendor.msm_irqbl_sdm630", "vendor.ril-daemon2",
    "vendor.ril-daemon3", "vendor.hvdcp_opti", "vendor.mdm_helper", "vendor.mdm_launcher",
    "dcvs-sh", "camera_lenovo_service", "fastmmi", "vendor.mmid", "mmi_diag",
    "feature_enabler_client", "vendor.vppservice", "vendor.qti.vibrator", "irsc_util",
    "qdcmss", "vendor.move_wifi_data", "vendor.port-bridge", "vendor.wigig_hostapd",
    "wifi-crda", "wifi-sdio-on",
}

# ------------------------------------------------- T3: peripheral but declared
T3_EXACT = {
    "vendor.fps_hal", "vendor.bluetooth-1-0-qti", "vendor.camera-provider-2-4",
    "vendor.cas-hal-1-2", "vendor.drm-widevine-hal-1-3", "vendor.media.omx",
    "vendor-qti-media-c2-hal-1-0", "neuralnetworks_hal_service", "vendor.wifi_hal_legacy",
    "vendor.dolby.hardware.dms@2.0-service", "dms-hal-2-0",
    "vendor.lenovo.battery-hal-2-0", "factory_hal_service", "vendor.lenovo.misc-hal-1-0",
    "vendor.lenovo.performance-hal-1-0", "vendor-factory-hal-1-0",
    "qti_esepowermanager_service_1_1", "alarm-hal-1-0", "vendor.capabilityconfigstore",
    "qccvndhalservice", "qteeconnector-hal-1-0", "soter-1-0", "tui_comm-1-0",
    "ifaa-2-0", "vendor.servicetracker-1-2", "vendor.limits-hal", "perf-hal-2-2",
    "pasr-hal-1-0", "iop-hal-2-0", "hqkitservice", "vendor.move_data_sh",
}

T2_RE = [
    (r"^vendor\.audio_tc\d+$", "factory audio FTM tool, oneshot+disabled"),
    (r"^dhcpcd_|^iprenew_", "DHCP client instances, all oneshot+disabled"),
]


def classify(name):
    if name in T0:
        return "T0", T0[name]
    if name in T4:
        return "T4", T4[name]
    if name in T1:
        return "T1", T1[name]
    if name in T3_EXACT:
        return "T3", "peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment"
    if name in T2_EXACT:
        return "T2", "peripheral daemon, no VINTF HAL declaration"
    for pat, why in T2_RE:
        if re.search(pat, name):
            return "T2", why
    return "T4", "unclassified by the rule table: needs an explicit decision"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("index", help="service-index.tsv")
    ap.add_argument("--tsv", action="store_true", help="emit tier TSV instead of markdown")
    args = ap.parse_args()

    rows = []
    with open(args.index, encoding="utf-8") as fh:
        header = fh.readline().rstrip("\n").split("\t")
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            cols = line.split("\t")
            if len(cols) < len(header):
                cols += [""] * (len(header) - len(cols))
            row = dict(zip(header, cols))
            if not row.get("service"):
                continue
            rows.append(row)

    out = []
    for r in rows:
        tier, why = classify(r["service"])
        r["tier"] = tier
        r["why"] = why
        out.append(r)

    counts = {}
    for r in out:
        counts[r["tier"]] = counts.get(r["tier"], 0) + 1
    print("| tier | services |", file=sys.stderr)
    print("| --- | ---: |", file=sys.stderr)
    for t in sorted(counts):
        print("| %s | %d |" % (t, counts[t]), file=sys.stderr)

    if args.tsv:
        print("tier\tservice\tclass\trc\tbinary\tinterfaces\twhy")
        for r in sorted(out, key=lambda x: (x["tier"], x["service"])):
            print("\t".join([r["tier"], r["service"], r["class"], r["rc"],
                             r["binary"], r["interfaces"], r["why"]]))
        return

    print("| tier | service | class | rc | binary | VINTF interface | why |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for r in sorted(out, key=lambda x: (x["tier"], x["service"])):
        print("| %s | `%s` | %s | %s | `%s` | %s | %s |" % (
            r["tier"], r["service"], r["class"] or "-", r["rc"] or "-",
            r["binary"] or "-", r["interfaces"] or "-", r["why"]))


if __name__ == "__main__":
    main()
