"""Ten Wi-Fi cycles on a wired TB371FC. Keep network identifiers off disk."""
import argparse
import re
import subprocess
import time


def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial")
    parser.add_argument("--adb", default="adb")
    args = parser.parse_args()
    require(re.fullmatch(r"[A-Za-z0-9]+", args.serial), "wired serial required")
    adb = [args.adb, "-s", args.serial]

    def run(*command):
        return subprocess.run([*adb, *command], check=True, stdout=subprocess.PIPE,
                              encoding="utf-8", timeout=12).stdout.strip()

    def shell(command):
        return run("shell", "-T", command)

    def system_state():
        state = shell("""set -e
cat /proc/sys/kernel/random/boot_id
for proc in system_server surfaceflinger audioserver com.android.networkstack.process; do
    pid=$(pidof "$proc")
    awk '{print $1,$22}' /proc/"$pid"/stat
done
grep '^oom_kill ' /sys/fs/cgroup/apps/memory.events""")
        require(len(state.splitlines()) == 6, "incomplete health read")
        return state

    def network():
        dump = shell("dumpsys connectivity")
        default = re.search(r"Active default network: ([0-9]+)", dump)
        if not default:
            return None
        net = int(default[1])
        for row in dump.splitlines():
            if not row.lstrip().startswith(f"NetworkAgentInfo{{network{{{net}}} "):
                continue
            caps = re.search(r"Capabilities: ([A-Z0-9_&]+)", row)
            if (caps and {"INTERNET", "VALIDATED"} <= set(caps[1].split("&"))
                    and "wlan0" in row and "WIFI" in row):
                return net
        return None

    def connected():
        net = network()
        if net is None:
            return None
        if "Wifi is connected to" not in shell("cmd wifi status"):
            return None
        if " inet " not in shell("ip -4 -o addr show wlan0"):
            return None
        if "dev wlan0 " not in shell("ip -4 route get 223.5.5.5"):
            return None
        return net

    def wait_for(query, timeout, reason):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            value = query()
            if value:
                return value
        raise TimeoutError(reason)

    wired = subprocess.check_output([args.adb, "-d", "get-serialno"], text=True, timeout=8)
    require(wired.strip() == args.serial, "USB transport required")
    require(shell("getprop ro.serialno") == args.serial, "wrong device")
    require(shell("getprop ro.product.device").lower() == "tb371fc", "wrong product")
    require(shell("getprop sys.boot_completed") == "1", "boot incomplete")
    baseline = system_state()
    initial = connected()
    require(initial is not None, "start on validated Wi-Fi with IPv4")
    seen = {initial}
    for cycle in range(1, 11):
        require(system_state() == baseline, "process, boot or OOM change")
        start = time.monotonic()
        try:
            require(not shell("cmd wifi set-wifi-enabled disabled"), "disable rejected")
            wait_for(lambda: "Wifi is disabled" in shell("cmd wifi status")
                     and network() is None, 15, "no disconnect")
        finally:
            require(not shell("cmd wifi set-wifi-enabled enabled"), "enable rejected")
        enabled = time.monotonic()
        net = wait_for(connected, 40, "no validated IPv4 Wi-Fi")
        require(net not in seen, "old network reused")
        seen.add(net)
        require(system_state() == baseline, "process, boot or OOM change")
        print(f"cycle={cycle} off={enabled-start:.2f}s "
              f"validated_ipv4={time.monotonic()-enabled:.2f}s", flush=True)


if __name__ == "__main__":
    main()
