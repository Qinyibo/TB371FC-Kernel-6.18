import sys
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh, adb

BIN = Path(r'E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\sys-hdr10p\libtonemap_test')
d = Pair()
t = d.u
adb('-t', t, 'push', str(BIN), '/data/local/tmp/libtonemap_test', timeout=30)
print(root(t, 'chmod 755 /data/local/tmp/libtonemap_test; /data/local/tmp/libtonemap_test 2>&1; rc=$?; rm -f /data/local/tmp/libtonemap_test; echo TONEMAP_TEST_RC=$rc', 60))
