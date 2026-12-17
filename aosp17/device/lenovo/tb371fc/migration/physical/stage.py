"""Create the physical TB371FC vendor delta in a fresh, private staging tree."""
from pathlib import Path
import hashlib
import os
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
root = Path.cwd() / "stage/vendor"
upper = Path.cwd() / "upper"
orig = Path.cwd() / "orig/vendor"
if not (orig.is_mount() and upper.is_mount() and not root.exists()):
    sys.exit("run through pack-native.sh with an empty workdir")
root.mkdir(parents=True)
subprocess.run(["cp", "-a", str(orig) + "/.", root], check=True)


def patch(name):
    targets = [line[6:] for line in (HERE / name).read_text().splitlines()
               if line.startswith("+++ b/")]
    with (HERE / name).open("rb") as stream:
        subprocess.run(["patch", "-p1", "--batch", "--forward", "--fuzz=0",
                        "--no-backup-if-mismatch"], cwd=root, stdin=stream, check=True)
    # GNU patch replaces the inode. Restore only the reviewed config files.
    for item in targets:
        src, dest = orig / item, root / item
        meta = src.stat()
        os.chown(dest, meta.st_uid, meta.st_gid)
        dest.chmod(meta.st_mode & 0o7777)
        os.setxattr(dest, "security.selinux", os.getxattr(src, "security.selinux"))


def label(path, context):
    os.setxattr(path, "security.selinux", ("u:object_r:" + context + ":s0\0").encode())


def put(name, payload, mode=0o644, group=0, context="vendor_configs_file"):
    path = root / name
    if path.is_symlink():
        sys.exit("unexpected link " + name)
    path.write_bytes(payload)
    os.chown(path, 0, group)
    path.chmod(mode)
    label(path, context)


def verified_inputs(manifest, payload):
    for line in manifest.read_text().splitlines():
        sha, name = line.split()
        if Path(name).name != name:
            raise ValueError(name)
        data = (payload / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(name)
        yield name, data


patch("board.patch")

# The existing Widevine 1.3 provider needs the exported CBS_init ABI.
# Only that service searches this directory. Do not change platform crypto.
private = root / "lib64/widevine"
private.mkdir(mode=0o755)
label(private, "vendor_file")
put("lib64/widevine/libcrypto.so", Path(sys.argv[4]).read_bytes(), context="vendor_file")

(root / "bin/vndservicemanager").write_bytes(Path(sys.argv[1]).read_bytes())
fstab = root / "etc/fstab.qcom"
alt = root / "etc/fstab.tb371fc"
if fstab.read_bytes() != alt.read_bytes():
    sys.exit("fstabs diverged")
alt.unlink()
os.link(fstab, alt)
for path in (HERE / "retired.txt").read_text().splitlines():
    (root / path).unlink()

put("etc/init/init.tb371fc.adsp.rc", (HERE / "init.tb371fc.adsp.rc").read_bytes())
put("bin/tb371fc-sensor-registry", (HERE / "tb371fc-sensor-registry").read_bytes(),
    0o755, 2000, "vendor_init-qcom-sensors-sh_exec")
label(root / "bin/hexagonrpcd", "vendor_adsprpcd_exec")
# The former media overlay supplied FUSE and Mesa. No camera test modules.
put("etc/init/tb371fc-boot-media.rc", (HERE / "tb371fc-boot-media.rc").read_bytes())
put("lib/modules/fuse.ko", (upper / "etc/tb371fc-boot-media/fuse.ko").read_bytes(),
    context="vendor_file")
for name in ["etc/seccomp_policy/mediaextractor.policy", "etc/media_codecs_c2.xml",
             "lib/egl/libGLESv2_mesa.so", "lib/egl/libEGL_mesa.so",
             "lib/egl/libgallium_dri.so", "lib64/egl/libEGL_mesa.so"]:
    subprocess.run(["cp", "-a", "--remove-destination", upper / name, root / name], check=True)
subprocess.run(["cp", "-a", upper / "lib/libgallium_dri.so", root / "lib/"], check=True)
for arch in ["lib", "lib64"]:
    old = arch + "/hw/vulkan.adreno.so"
    driver = upper / old
    if not re.search(b"freedreno|Turnip", driver.read_bytes()):
        sys.exit("wrong Vulkan driver " + str(driver))
    put(arch + "/hw/vulkan.freedreno.so", driver.read_bytes(),
        group=2000, context="same_process_hal_file")

# The four platform modules come from the booted ACK build. Replace the
# inherited S5K4H7 object with the matching source build.
camera = HERE.parent.parent / "camera"
for name, data in verified_inputs(camera / "modules.sha256", Path(sys.argv[3])):
    if not name.endswith(".ko"):
        raise ValueError(name)
    put("lib/modules/" + name, data, context="vendor_file")
put("etc/init/tb371fc-camera.rc", (camera / "tb371fc-camera.rc").read_bytes())

# Install only the selected AIDL store. The 66 vendor-variant dependencies
# are private to its process. The platform publishes the ten LLNDK imports.
codec = HERE.parent.parent / "venus"
payload = Path(sys.argv[2])
service = "android.hardware.media.c2-default-service"
policy = "android.hardware.media.c2-default-seccomp_policy"
libdir = root / "lib64/codec2-venus"
libdir.mkdir(mode=0o755)
label(libdir, "vendor_file")
for name, data in verified_inputs(codec / "inputs.sha256", payload):
    if name == service:
        put("bin/hw/" + name, data, 0o755, 2000, "mediacodec_exec")
    elif name == policy:
        put("etc/seccomp_policy/" + name, data)
    elif name.endswith(".so"):
        put("lib64/codec2-venus/" + name, data, context="vendor_file")
    else:
        raise ValueError(name)
extra = "android.hardware.media.c2-extended-seccomp_policy"
put("etc/seccomp_policy/" + extra, (codec / extra).read_bytes())
put("etc/init/tb371fc-codec2-venus.rc", (codec / "tb371fc-codec2-venus.rc").read_bytes())
put("etc/vintf/manifest/tb371fc-codec2-venus.xml",
    (codec / "tb371fc-codec2-venus.xml").read_bytes())
# Preserve the product's existing isolated A17 dependencies for this HAL.
# Native product builds resolve the same DT_NEEDED list directly via Soong.
power = HERE.parent.parent / "power"
service = "android.hardware.power-service.tb371fc"
for name, data in verified_inputs(power / "inputs.sha256", Path(sys.argv[5])):
    if name == service:
        put("bin/hw/" + name, data, 0o755, 2000, "hal_power_default_exec")
    elif name == "libperfmgr.so":
        put("lib64/a17-hals/" + name, data, context="vendor_file")
    else:
        raise ValueError(name)
put("etc/powerhint.json", (power / "powerhint.json").read_bytes())
put("etc/vintf/manifest/power.tb371fc.xml", (power / "power.tb371fc.xml").read_bytes())
rc = (power / "power.tb371fc.rc").read_text()
put("etc/init/power.tb371fc.rc",
    (rc.rstrip() + "\n    setenv LD_LIBRARY_PATH /vendor/lib64/a17-hals\n").encode())

contexts = root / "etc/selinux/vendor_file_contexts"
text = contexts.read_text()
old = [r"/(vendor|system/vendor)/bin/hw/android\.hardware\.media\.omx@1\.0-service",
       r"/vendor/bin/hw/vendor\.qti\.media\.c2@1\.0-service"]
for entry in old:
    text, n = re.subn("^" + re.escape(entry) + r"[ \t]+u:object_r:mediacodec_exec:s0\n",
                      "", text, flags=re.MULTILINE)
    if n != 1:
        raise ValueError(entry)
for suffix in (".example", ""):
    entry = r"/(vendor|system/vendor)/bin/hw/android\.hardware\.power-service" + suffix
    text, n = re.subn("^" + re.escape(entry) + r"[ \t]+u:object_r:hal_power_default_exec:s0\n",
                      "", text, flags=re.MULTILINE)
    if n != 1:
        raise ValueError(entry)
text = text.rstrip() + "\n" + (
    r"/(vendor|system/vendor)/bin/hw/android\.hardware\.power-service\.tb371fc"
    "   u:object_r:hal_power_default_exec:s0\n")
contexts.write_text(text.rstrip() + "\n" +
                    r"/(vendor|system/vendor)/bin/hw/android\.hardware\.media\.c2-default-service"
                    "   u:object_r:mediacodec_exec:s0\n")
