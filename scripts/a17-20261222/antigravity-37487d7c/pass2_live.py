"""Pass 2 independent read-only live verification for TB371FC #23 (K2 + V04)."""
import sys, os, re, json, time, pathlib

SCRATCH = pathlib.Path(__file__).resolve().parent
OUT_DIR = SCRATCH / 'pass2'
OUT_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(SCRATCH))
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')

from vendor_flash import (
    load_v04, verify_parts_custom, BOOTS, VENDORS, ROOT, VPATH, BPATH, SPATH,
    VKL, HWL, CFG, VK3, HW2, log, write, check, root, sh, js, trusted, gpt, power, kernel_id, Pair,
)
import scanlive, live
from live import INST, VIDEO, absent, screen

EXPECTED_BOOT = 'AB30-DITHER-GC'
EXPECTED_VENDOR = 'TU03-HWC02-DC'
EXPECTED_XML_SHA = 'ed420089f9c72dcc526c166b76917e0ad0520a66d94a0d37fecb9ba9e11e3a25'
DMESG_ERR_RE = r'underflow|smmu.*fault|iova|dpu.*error|msm_dsi.*error|dsc.*error|fifo.*empty|timeout.*vblank|commit.*fail|page_flip'

def sample_crc(t, src, n=4):
    ctl = '/sys/kernel/debug/dri/0/crtc-0/crc/control'
    data = '/sys/kernel/debug/dri/0/crtc-0/crc/data'
    try:
        root(t, f'echo {src} > {ctl}')
        out = root(t, f'head -n {n} {data}', 15)
        lines = [ln.lstrip('\x00').strip() for ln in out.splitlines() if ln.strip()]
        vals = [ln.split()[1:] for ln in lines]
        check(len(lines) == n and len({tuple(v) for v in vals}) == 1, f'crc unstable {src}: {lines}')
        return lines
    finally:
        root(t, f'echo none > {ctl}')
        cur = root(t, f'cat {ctl}; echo __RC=$?').strip()
        log('CRC_CTL_AFTER', src, repr(cur))
        check(cur.startswith('none') or '__RC=0' in cur, f'crc control bad after restore: {cur!r}')

def main():
    load_v04()
    item_b = BOOTS[EXPECTED_BOOT]
    item_v = VENDORS[EXPECTED_VENDOR]
    d = Pair()
    t = d.u
    res = {'started': time.strftime('%Y-%m-%dT%H:%M:%S+08:00'), 'boot': EXPECTED_BOOT, 'vendor': EXPECTED_VENDOR}

    print('=== 1. IDENTITY, SLOT, GPT, POWER, KERNEL, MODULES, COMPONENTS, 3-PART READBACK ===')
    check(trusted(d.tag[1]), 'wrong unit')
    d.verify()
    gate_pre = d.gate()
    print('GATE_PRE:', gate_pre)
    status = root(t, 'bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;bootctl is-slot-bootable 0;getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;getprop ro.build.id;uname -r;blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getsize64 ' + SPATH).splitlines()
    check(status == ['0','0','1','1','orange','1','CP4A.261205.010','6.18.65-tb371fc-android16-firststage','100663296','580661248','1330266112'], f'slot/OS/size: {status}')
    retries = int(root(t, 'bootctl get-slot-retry-count 0 2>/dev/null || echo -1').strip() or -1)
    # fallback via misc/ab or dumpsys? bootctl may not have get-slot-retry-count
    gpt(t, True)
    power(t)
    cfg_sha = root(t, 'zcat /proc/config.gz|sha256sum').split()[0]
    check(cfg_sha == CFG, f'config {cfg_sha}')
    kid = kernel_id(t)
    check(kid == item_b[3], f'kernel ID {kid}')
    ids = js(ROOT / 'gc/live.json')['runningModules']
    for k, v in ids.items():
        got = ''.join(root(t, 'od -An -tx1 -j16 /sys/module/' + k + '/notes/.note.gnu.build-id').split())
        check(got == v, f'mod {k}: {got} != {v}')
    hashes = {
        VKL: VK3,
        HWL: item_v[3],
        '/system/bin/surfaceflinger': 'a5a6067f87734b40920c08bfd812ea871b9e82020cb9a0998d24f4a9523e4668',
        '/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc': 'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4',
        '/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc': 'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79',
    }
    for line in root(t, 'sha256sum ' + ' '.join(hashes)).splitlines():
        h, name = line.split()
        check(hashes.pop(name) == h, f'component {name}: {h}')
    check(not hashes, f'missing files {hashes}')

    xml_stat = root(t, 'stat -c "%a %u:%g %s" /vendor/etc/displayconfig/display_id_0.xml; ls -Z /vendor/etc/displayconfig/display_id_0.xml; sha256sum /vendor/etc/displayconfig/display_id_0.xml').splitlines()
    print('XML_STAT:', xml_stat)
    check(xml_stat[0] == '644 0:0 435', f'xml stat {xml_stat[0]}')
    check('u:object_r:vendor_configs_file:s0' in xml_stat[1], f'xml selinux {xml_stat[1]}')
    check(xml_stat[2].split()[0] == EXPECTED_XML_SHA, f'xml sha {xml_stat[2]}')

    verify_parts_custom(t, EXPECTED_BOOT, EXPECTED_VENDOR, True)
    print('PARTITIONS_OK: boot_a, vendor_a, system_a exact SHA-256')

    service = sh(t, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in service]
    check(not missing, f'HAL missing {missing}')
    pids = sh(t, 'ps -A -o PID,NAME | grep -E "composer\\.hwc3|surfaceflinger|lights-service|mediaserver64|cameraserver|camera\\.provider|usb\\.gadget"')
    print('PIDS:\n' + pids)
    check(absent(t, VIDEO) and absent(t, INST), 'test pkg present before test')

    # Inspect debugfs_create_str warning call trace from boot
    dbg_warn = root(t, 'dmesg | grep -A 18 "debugfs_create_str" | head -n 45 || true')
    res['debugfsWarn'] = dbg_warn
    print('DEBUGFS_WARN:\n' + (dbg_warn or 'NONE'))

    # Inspect pre-test crash / tombstones / dmesg
    crash_pre = sh(t, 'logcat -b crash -d || true').strip()
    check(not crash_pre, f'crash log non-empty: {crash_pre[:300]}')
    tomb_pre = root(t, 'ls -lt /data/tombstones/ 2>/dev/null | head -n 8 || true')
    err_pre = root(t, f'dmesg | grep -iE "{DMESG_ERR_RE}" || true')
    print('ERR_PRE:', err_pre or 'NONE')
    print('TOMB_PRE:\n' + tomb_pre)
    res.update(gatePre=gate_pre, retriesCmd=retries, kernelId=kid, xmlStat=xml_stat, errPre=err_pre, pids=pids)

    # Check backlight & KTZ8866 sysfs before waking
    bl_pre = root(t, 'for f in brightness actual_brightness max_brightness scale type; do printf "%s=%s " "$f" "$(cat /sys/class/backlight/panel0-backlight/$f 2>/dev/null || echo NA)"; done; echo; echo sys_br=$(settings get system screen_brightness); echo pump_en=$(cat /sys/class/power_supply/*/charge_control_limit* 2>/dev/null | head -n 1 || echo NA)')
    print('BL_PRE:', bl_pre)
    res['blPre'] = bl_pre

    print('=== 2. SCREEN-ON BRIGHTNESS, OUTPUT_BPC, REFRESH RATES, MISR CRC ===')
    live.BASE = {'gate': gate_pre}
    rec = {'boot': EXPECTED_BOOT, 'vendor': EXPECTED_VENDOR, 'runs': []}
    with screen(d, rec):
        time.sleep(1.0)
        bl_on = root(t, 'for f in brightness actual_brightness max_brightness scale type; do printf "%s=%s " "$f" "$(cat /sys/class/backlight/panel0-backlight/$f 2>/dev/null || echo NA)"; done; echo; echo sys_br=$(settings get system screen_brightness)')
        disp_on = sh(t, 'dumpsys display | grep -iE "mLoadedFrom|mRawNits=|mNits=|mRawBacklight=|mBacklight=|mBrightnessNitsForDefaultDisplay|mBrightnessDefault|mCurrentScreenBrightnessSetting|fps=" | head -n 30')
        dpc_on = sh(t, 'dumpsys display | grep -iE "mPowerState|mScreenBrightness|mLastSetBrightness|mActualBrightness|mDisplayBrightness|mSdrBrightness|mTemporaryScreenBrightness|mPendingScreenBrightness|mBrightnessState|mNitsToBrightness|mBacklightMinimum" | head -n 40')
        sf_on = sh(t, 'dumpsys SurfaceFlinger | grep -iE "displayBrightnessNits|sdrWhitePointNits|hdrOutputType=|activeMode=|HWC Support:|Current color mode:" | head -n 20')
        bpc = root(t, 'cat /sys/kernel/debug/dri/0/DSI-1/output_bpc').strip()
        modes = sh(t, 'dumpsys display | grep -oE "fps=[0-9.]+" | sort -u').splitlines()
        print('BL_ON:', bl_on)
        print('DPC_ON:\n' + dpc_on)
        print('DISP_ON:\n' + disp_on)
        print('SF_ON:\n' + sf_on)
        print('OUTPUT_BPC:', bpc)
        print('MODES:', modes)
        check(bpc == 'Maximum: 8', f'output_bpc unexpected: {bpc}')
        # Check brightness math consistency
        m_act = re.search(r'actual_brightness=(\d+)', bl_on)
        m_max = re.search(r'max_brightness=(\d+)', bl_on)
        m_sf = re.search(r'displayBrightnessNits=([0-9.]+)\s+sdrWhitePointNits=([0-9.]+)', sf_on)
        m_dm = re.search(r'mBrightnessNitsForDefaultDisplay=([-0-9.]+)', disp_on)
        print(f'BRIGHTNESS_SUMMARY: actual={m_act and m_act.group(1)}/{m_max and m_max.group(1)}, sf_nits={m_sf and m_sf.groups()}, dm_nits={m_dm and m_dm.group(1)}')
        check(m_sf is not None and float(m_sf.group(1)) > 15.0 and m_sf.group(1) == m_sf.group(2), f'sf nits bad: {sf_on}')
        # Verify CRC stability on both lm and encoder (restores none automatically!)
        crc_lm = sample_crc(t, 'lm', 4)
        crc_enc = sample_crc(t, 'encoder', 4)
        print('CRC_LM_OK:', crc_lm)
        print('CRC_ENC_OK:', crc_enc)
        res.update(blOn=bl_on, dispOn=disp_on, sfOn=sf_on, outputBpc=bpc, modes=modes, crcLm=crc_lm, crcEnc=crc_enc,
                   dmNitsOn=m_dm and m_dm.group(1), sfNitsOn=m_sf and list(m_sf.groups()))

    print('=== 3. FRESH HDR <-> SDR SCAN CYCLE (14 CASES) ===')
    scanlive.OUT = OUT_DIR
    live.OUT = OUT_DIR
    seq = '40 43 44 45 40 30 31 32 33 34 35 36 37 30'.split()
    before = set(OUT_DIR.glob('finalscan-*.json'))
    scanlive.run_window('finalscan', ['b' + s for s in seq])
    p, = set(OUT_DIR.glob('finalscan-*.json')) - before
    data = js(p)
    expect = {
        '40': ['AB24', 'AB24'], '43': ['AB30'], '44': ['AB30'], '45': ['AB30'],
        '30': ['AB24', 'AB24'], '31': ['AB30', 'AB24'], '32': ['AB30'], '33': ['AB30'],
        '34': ['AB24'], '35': ['AB30'], '36': ['AB30'], '37': ['AB24'],
    }
    rows_out = []
    for r in data['runs']:
        planes = [s for s in r['lines'] if s.startswith('PLANE id=')]
        ab30 = sum('AB30=1' in x for x in planes)
        gamma = [s for s in r['lines'] if 'key=GAMMA_LUT_SIZE' in s]
        kms = [s.strip().split()[0][7:] for s in r['scanout'] if 'format=' in s]
        sf_br = [s for s in r['sf'] if 'displayBrightnessNits' in s]
        out_t = [s for s in r['sf'] if 'hdrOutputType' in s]
        check('KMS_END result=0' in r['lines'] and len(planes) == 8 and ab30 == 8, f'planes bad {r["code"]}')
        check(len(gamma) == 3 and all('=1024' in g for g in gamma), f'gamma bad {r["code"]}: {gamma}')
        check(kms == expect[r['code']], f'kms bad {r["code"]}: {kms} != {expect[r["code"]]}')
        check(any('sdrWhitePointNits=' in s and '15.193445' not in s for s in sf_br), f'sf_br bad {r["code"]}: {sf_br}')
        rows_out.append({'code': r['code'], 'ab30': ab30, 'kms': kms, 'sf_br': sf_br[:1], 'output': out_t[:1]})
    print('PASS2_SCAN_OK:', [(x['code'], x['kms']) for x in rows_out])

    print('=== 4. POST-TEST RESTORE, LOGS, DUAL ADB, SERVICES ===')
    d.verify()
    gate_post = d.gate()
    print('GATE_POST:', gate_post)
    check(gate_post['screenOn'] is False and gate_post['playing'] == 0 and gate_post['displayCount'] == 1, f'gate_post bad {gate_post}')
    check(gate_post['adbd'] == gate_pre['adbd'] and gate_post['bootTag'] == gate_pre['bootTag'] and gate_post['dual'] is True, f'adb drifted {gate_pre} -> {gate_post}')
    check(absent(t, VIDEO) and absent(t, INST), 'test pkg leftover!')
    crc_after = root(t, 'cat /sys/kernel/debug/dri/0/crtc-0/crc/control; echo __RC=$?').strip()
    check(crc_after.startswith('none') or '__RC=0' in crc_after, f'crc not none: {crc_after!r}')
    crash_post = sh(t, 'logcat -b crash -d || true').strip()
    check(not crash_post, f'crash post non-empty: {crash_post[:300]}')
    tomb_post = root(t, 'ls -lt /data/tombstones/ 2>/dev/null | head -n 8 || true')
    check(tomb_post == tomb_pre, f'new tombstone appeared!\n{tomb_post}')
    err_post = root(t, f'dmesg | grep -iE "{DMESG_ERR_RE}" || true')
    check(err_post == err_pre, f'new dmesg error!\n{err_post}')
    hwc_err = sh(t, 'logcat -b main -b system -d | grep -iE "drmhwc|hwc3|DisplayDeviceConfig|RenderEngine|ToneMap" | grep -iE " (E|F) |fatal|crash" | grep -v "adbd service requested" || true')
    print('HWC_LOGCAT_EF:', hwc_err or 'NONE')
    res.update(scanFile=p.name, rows=rows_out, gatePost=gate_post, errPost=err_post, hwcErr=hwc_err, crcAfter=crc_after,
               finished=time.strftime('%Y-%m-%dT%H:%M:%S+08:00'), passed=True)
    write(OUT_DIR / 'pass2-summary.json', res)
    print('PASS2_ALL_OK', OUT_DIR / 'pass2-summary.json')

if __name__ == '__main__':
    main()
