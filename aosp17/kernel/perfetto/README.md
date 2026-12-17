# AOSP Perfetto on TB371FC

The shipped Android 17 traced binds a VSOCK producer listener as well as
its Unix sockets. The board needs the socket family. It does not need a
hypervisor transport for local tracing. Merge perfetto.config into the
ACK 6.18.65 device configuration before olddefconfig. Require
CONFIG_VSOCKETS=y in the final config and recheck the module ABI.

## M1 live diagnostic (not a cold-boot result)

On <DEVICE-SERIAL>, boot df3ee2c4-7415-42c1-b6b8-01ba4d0af513, the early-UFS boot
and Thermal01 vendor had CONFIG_VSOCKETS unset. The device repeatedly logged

    host_impl.cc:163 Failed to create vsock://-1:2010 (errno: 97, Address family not supported by protocol)

Building the unmodified net/vmw_vsock core with Clang r596125 against the
deployed output matched all 77 required CRCs. Module SHA-256 was
3c0eebe92bdc296e60c3fcc45e1d4840c92cbe49d026bae80611592681158bb1.
A single RAM-only module load at uptime 1060.78 s let init recover without
a property change, service restart command or transport module.

    service.cc:304 Started traced, listening on /dev/socket/traced_producer /dev/socket/traced_consumer
    probes_producer.cc:435 Connected to the service
    1068.18 running 18838
    1761.22 running 18838
    Service: Perfetto v58.3 (N/A)
    linux.sys_stats                          perfetto.traced_probes (2)

Only CONFIG_VSOCKETS switched on in the isolated olddefconfig comparison.
The two diagnostic and loopback defaults were explicitly left off.
Keep the test module out of the product. Verify a fresh boot without a
manual load, stable traced PID, and both linux.ftrace and linux.sys_stats
in perfetto --query before claiming the persistent fix.

## M1 perfetto122 persistent test

Run the build and module checks in ../cpustats/README.md. The final
configuration adds VSOCKETS=y without a virtual transport. To replay
the single-step repack from the exact BTF-only boot tested on the device:

```sh
bash ../cpustats/repack-kernel.sh "$NATIVE122_BOOT" "$WORK/out/arch/arm64/boot/Image.gz" \
  a8d4f0328b0c3e3361035fefc44d6d9b81de6ad95ab7de281d7ffd5eec96a66e "$WORK/pack"
python3 verify-trace.py "$ADB" "$SERIAL" "$AOSP/external/perfetto" "$NEW_DIR"
```

Use AOSP host aprotoc on PATH. The check decodes the real trace with
the matching source schema. Keep the capture local. adb.exe inserted
CRLF in a raw binary pipe, so the test encodes before transport.
On this build the CLI printed "Wrote 0 bytes into stdout" despite the
38,577-byte decoded trace. Check samples instead of the CLI byte count.

- Boot SHA-256 37f146cb316808ccfc0203c012e9436870b27e96d67a4fd298001152593d047e (64,135,168 bytes).
- Image.gz 94228c425da66e115aa574f53c5ed547263c81e5e5f258aeb722852f343ba1e1.
- Boot readback and runtime config matched. DTB, ramdisk and Thermal01
  unchanged. 16,179 prior exports unchanged and 8,549 CRC checks passed.
- Bootloader reboot to ADB 25.719 s, early mount 3 ms, slot A successful,
  boot completed and user 0 unlocked. No manual module insertion.
- Boot 5672b971-027d-47b6-877a-ef77278ab007, traced 1418, traced_probes
  1413. Both linux.ftrace and linux.sys_stats advertised. The 2.5 s
  sys_stats trace returned 13 samples per CPU on CPUs 0-7, with time
  deltas of 2.28-2.34 s. Independent cpustatsd ring test passed for 60 s.
  fuseMedia and dmabufStats still report separate loader errors.
