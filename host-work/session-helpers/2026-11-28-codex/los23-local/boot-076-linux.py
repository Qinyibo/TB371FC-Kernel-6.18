#!/usr/bin/env python3
"""boot-076-linux.py — 按 Codex 的既有流程把 TB371FC 引导到 Linux 6.18。

流程（与 work/TB371FC-los23-collab-review/scripts/los23/host/test-native-los.py 一致）：
  1. fastboot reboot recovery
  2. 打开 STAGE1 串口（serial_number == TB371FC-R108-STAGE1，115200）
  3. 一直读到 '6.18 handoff ready: waiting for one host trigger'
     （同时要求 'online CPUs: 0'）后再发 b'TB371FC-LINUX618\\n'
  4. 等 TB371FC-LINUX618-DIAG 的 adb 上线

用法：
  python boot-076-linux.py            # 完整流程
  python boot-076-linux.py --listen   # 只监听串口并打印，不发触发串
"""
import argparse, os, subprocess, sys, time

ADB = r"E:\android-sdk\platform-tools\adb.exe"
FB  = r"E:\android-sdk\platform-tools\fastboot.exe"
SERIAL = "<DEVICE-SERIAL>"
TRIGGER = b"TB371FC-LINUX618\n"
STAGE1_MARK = b"6.18 handoff ready: waiting for one host trigger"
STAGE1_ID = "TB371FC-R108-STAGE1"
STAGE2_ID = "TB371FC-LINUX618-DIAG"

os.environ["ADB_LIBUSB"] = "1"

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    print("pyserial 缺失：python -m pip install pyserial")
    sys.exit(2)


def run(args, timeout=60):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return (p.returncode, (p.stdout or "") + (p.stderr or ""))
    except subprocess.TimeoutExpired:
        return (None, "timeout")


def adb_devices():
    _, out = run([ADB, "devices"], 20)
    return out


def find_stage1():
    for p in list_ports.comports():
        if (p.serial_number or "") == STAGE1_ID:
            return p.device
    # 退路：按 hwid/vid 找 1d6b:0104 且描述含 R108
    for p in list_ports.comports():
        d = (p.description or "") + (p.hwid or "")
        if "R108-STAGE1" in d:
            return p.device
    # Windows 实测：serial_number 常为空、hwid 里也没有 R108 字样，只能按 VID:PID 认
    for p in list_ports.comports():
        if p.vid == 0x1D6B and p.pid == 0x0104:
            return p.device
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", action="store_true", help="只监听，不发触发串")
    ap.add_argument("--wait-com", type=int, default=90)
    ap.add_argument("--wait-adb", type=int, default=300)
    ap.add_argument("--log", default="boot-076-linux.log")
    a = ap.parse_args()

    logf = open(a.log, "a", encoding="utf-8")

    def log(m):
        line = f"{time.strftime('%H:%M:%S')} {m}"
        print(line, flush=True)
        logf.write(line + "\n"); logf.flush()

    log("=== boot start ===")

    if not a.listen:
        rc, out = run([FB, "devices"], 20)
        log(f"fastboot devices: {out.strip()}")
        if SERIAL not in out:
            log("FAIL: 不在 fastboot")
            return 2
        rc, out = run([FB, "-s", SERIAL, "reboot", "recovery"], 30)
        log(f"reboot recovery: {out.strip()}")

    dev = None
    t0 = time.time()
    while time.time() - t0 < a.wait_com:
        dev = find_stage1()
        if dev:
            break
        time.sleep(0.5)
    if not dev:
        log(f"FAIL: {a.wait_com}s 内没有 {STAGE1_ID} 串口")
        return 3
    log(f"stage1 serial = {dev}")

    try:
        ser = serial.Serial(dev, 115200, timeout=0.2, write_timeout=5)
    except Exception as e:
        log(f"FAIL: 打开串口失败 {e}")
        return 4

    buf = b""
    sent = False
    t1 = time.time()
    while time.time() - t1 < 120:
        try:
            d = ser.read(4096)
        except Exception as e:
            log(f"read err {e}"); break
        if d:
            buf += d
            txt = d.decode("utf-8", "replace")
            for line in txt.splitlines():
                if line.strip():
                    log(f"  serial| {line.strip()[:160]}")
            if (not sent) and (not a.listen) and (STAGE1_MARK in buf) and (b"online CPUs: 0" in buf):
                ser.write(TRIGGER); ser.flush()
                log(">>> trigger sent (after handoff ready)")
                sent = True
                t1 = time.time()
        if sent and time.time() - t1 > 8:
            break
        # 没发触发串时，一旦 ADB 已经起来就退出监听
        if a.listen and "device" in adb_devices():
            log("adb already up, stop listening"); break
    try:
        ser.close()
    except Exception:
        pass

    if a.listen:
        return 0
    if not sent:
        log("WARN: 没等到 handoff ready，未发触发串")

    t0 = time.time()
    while time.time() - t0 < a.wait_adb:
        out = adb_devices()
        if STAGE2_ID in out:
            log("=== adb up: TB371FC-LINUX618-DIAG ===")
            return 0
        time.sleep(2)
    log("WARN: adb 未就绪")
    return 0


if __name__ == "__main__":
    sys.exit(main())
