import unittest
from unittest import mock
import wireless_events as w

class FirstWiredPairTest(unittest.TestCase):
    def test_wired_paired_first_appearance_enables_once_even_persist_off(self):
        state={"put":0}
        def fake_call(*a,**k):
            cmd=" ".join(map(str,a))
            if "settings put global adb_wifi_enabled 1" in cmd:
                state["put"]+=1
                return ""
            if "getprop" in cmd and "settings get" in cmd:
                return "0 0"
            if "getprop" in cmd:
                return "0"
            if "settings get global adb_wifi_enabled" in cmd:
                return "1" if state["put"] else "0"
            if "mdns" in cmd:
                return ""
            raise AssertionError(cmd)
        with mock.patch.object(w,"SERIAL","SER"), \
             mock.patch.object(w,"devices",return_value={"SER":"usb0"}), \
             mock.patch.object(w,"endpoints",return_value=None), \
             mock.patch.object(w,"call",side_effect=fake_call), \
             mock.patch.object(w,"identity",return_value=("boot-1","x")), \
             mock.patch.object(w,"verify"):
            obs=w.Observer()
            obs.changed()
            obs.changed()
        self.assertEqual(state["put"],1)
