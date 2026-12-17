"""Exercise the generated fingerprint startup gates without Android or devices."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

packer = Path(__file__).with_name("pack-ack618-ufs-cloud.sh").read_text()
early = packer.split("setprop vendor.gatekeeper.disable_spu true\n", 1)[1].split("\nFPEARLY\n", 1)[0]
fallback = packer.split("<<'FPSH'\n", 1)[1].split("\nFPSH\n", 1)[0]
fallback = 'if [ "$(getprop init.svc.vendor.gatekeeper-1-0)' + fallback.split(
    'if [ "$(getprop init.svc.vendor.gatekeeper-1-0)', 1
)[1]
mocks = r'''
pidof() {
    [ "$1" = qseecomd ] || return 2
    if [ -f "$TEST_DIR/restarted" ]; then echo 322; return 0; fi
    [ "$MODE" != stale ] || return 1
    echo 321
}
getprop() {
    case "$1" in
        vendor.sys.listeners.registered)
            case "$MODE" in
                unready) echo false ;;
                delayed) if [ -f "$TEST_DIR/slept" ]; then echo true; else echo false; fi ;;
                *) echo true ;;
            esac ;;
        init.svc.*) echo stopped ;;
        *) return 2 ;;
    esac
}
sleep() { touch "$TEST_DIR/slept"; }
start() { echo "$1" >> "$TEST_DIR/started"; }
qsee_mock() { echo daemon >> "$TEST_DIR/started"; }
timeout() {
    echo hmac >> "$TEST_DIR/started"
    if [ "$MODE" = hmacfail ]; then return 5; fi
    if [ "$MODE" = restarted ]; then touch "$TEST_DIR/restarted"; fi
    return 0
}
'''
def exercise(script, mode, expected_rc, started, old_marker=None):
    with TemporaryDirectory() as d:
        base = Path(d)
        if old_marker is not None:
            (base / "ready").write_text(f"{old_marker}\n")
        isolated = script.replace("/dev/.tb371fc_fp_qsee_ready_pid", '"$TEST_DIR/ready"')
        isolated = isolated.replace("/vendor/bin/qseecomd", "qsee_mock").replace("/dev/kmsg", "/dev/null")
        r = subprocess.run(
            ["sh", "-c", mocks + "\n" + isolated],
            env={**os.environ, "MODE": mode, "TEST_DIR": d},
            capture_output=True,
            text=True,
            check=False,
        )
        actual = (base / "started").read_text().splitlines() if (base / "started").exists() else []
        assert (r.returncode, actual) == (expected_rc, started), (mode, r.returncode, actual, r.stderr)
        if script == early:
            assert (base / "ready").exists() == ("vendor.fps_hal" in started), mode

gk = "vendor.gatekeeper-1-0"
fp = "vendor.fps_hal"
exercise(early, "ready", 0, ["hmac", gk, fp])
exercise(early, "delayed", 0, ["hmac", gk, fp])
exercise(early, "unready", 1, [gk])
exercise(early, "stale", 1, [gk])
exercise(early, "hmacfail", 1, ["hmac", gk])
exercise(early, "restarted", 1, ["hmac", gk])
exercise(fallback, "ready", 0, [gk, fp], old_marker=321)
exercise(fallback, "ready", 0, [gk], old_marker=320)
exercise(fallback, "ready", 0, [gk])
exercise(fallback, "unready", 0, [gk], old_marker=321)
print("10 fingerprint readiness cases passed")
