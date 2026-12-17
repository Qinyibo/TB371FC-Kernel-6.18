#!/usr/bin/env python3
"""Dump full USB configuration/interface/endpoint descriptors for the TB371FC gadget.

Read-only. Uses WinUSB-bound interfaces through libusb; only asks for descriptors,
never claims an interface or sends anything to the device.
"""
import sys
import usb.core
import usb.util

try:
    import libusb_package
    BACKEND = libusb_package.get_libusb1_backend()
except Exception:
    BACKEND = None

VID = 0x1D6B
ALSO = {0x18D1: 'fastboot'}


def dump(dev):
    print(f"== device {dev.idVendor:04x}:{dev.idProduct:04x} "
          f"bcdUSB={dev.bcdUSB:#06x} bcdDevice={dev.bcdDevice:#06x} "
          f"class={dev.bDeviceClass:#04x}/{dev.bDeviceSubClass:#04x}/{dev.bDeviceProtocol:#04x} "
          f"MaxPacket0={dev.bMaxPacketSize0} speed={dev.speed}")
    try:
        print(f"   manufacturer={usb.util.get_string(dev, dev.iManufacturer)}")
        print(f"   product     ={usb.util.get_string(dev, dev.iProduct)}")
        print(f"   serial      ={usb.util.get_string(dev, dev.iSerialNumber)}")
    except Exception as e:
        print(f"   strings unavailable: {e}")

    for cfg in dev:
        print(f"   -- configuration {cfg.bConfigurationValue}: "
              f"attrs={cfg.bmAttributes:#04x} maxpower={cfg.bMaxPower * 2} mA")
        for intf in cfg:
            print(f"      interface {intf.bInterfaceNumber}.{intf.bAlternateSetting}: "
                  f"class={intf.bInterfaceClass:#04x} subclass={intf.bInterfaceSubClass:#04x} "
                  f"protocol={intf.bInterfaceProtocol:#04x}")
            try:
                alt = usb.util.get_string(dev, intf.iInterface)
                if alt:
                    print(f"        name={alt}")
            except Exception:
                pass
            for ep in intf:
                print(f"        endpoint {ep.bEndpointAddress:#04x} "
                      f"type={usb.util.endpoint_type(ep.bmAttributes)} "
                      f"dir={usb.util.endpoint_direction(ep.bEndpointAddress)} "
                      f"maxpkt={ep.wMaxPacketSize} interval={ep.bInterval}")


def main():
    found = 0
    for dev in usb.core.find(find_all=True, backend=BACKEND):
        if dev.idVendor == VID or dev.idVendor in ALSO:
            found += 1
            try:
                dump(dev)
            except Exception as e:
                print(f"!! {dev.idVendor:04x}:{dev.idProduct:04x} dump failed: {e}")
            print()
    if not found:
        print("no TB371FC or bootloader USB device present")
    return 0


if __name__ == '__main__':
    sys.exit(main())
