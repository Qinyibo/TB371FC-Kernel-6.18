"""Stage the two FBE boot variants from the verified ordinary-boot inputs."""

import argparse
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("ramdisk", type=Path)
parser.add_argument("vendor", type=Path, help="writable copy of the verified vendor overlay")
parser.add_argument("out", type=Path)
parser.add_argument("variant", choices=("initialize", "normal"))
args = parser.parse_args()


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected baseline: {old[:80]!r}")
    return text.replace(old, new, 1)


args.out.mkdir()
stage = (args.ramdisk / "init").read_text()
begin = stage.index("\nmetadata_loop=/sys/class/block/loop7\n")
end = stage.index("\nscratch_misc=/tb371fc-test-misc.img\n", begin)
stage = stage[:begin] + stage[end:]
stage = replace_once(
    stage,
    "/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop 'test storage is not read-only'",
    "/bin/tb371fc-android-guard prepare-persistent > /dev/kmsg 2>&1 || abort_transfer 'physical data guard refused the layout'",
)
stage = replace_once(stage, "Android init with UFS read-only", "Android init with physical userdata and metadata")
(args.out / "init").write_text(stage)

fstab = (args.ramdisk / "fstab.tb371fc").read_text()
fstab = replace_once(fstab, "/dev/block/loop7 /metadata ", "/dev/block/by-name/metadata /metadata ")
(args.out / "fstab.tb371fc").write_text(fstab)

original_row = (
    "/dev/block/loop6 /data f2fs noatime,nosuid,nodev,discard "
    "latemount,wait,fileencryption=aes-256-xts:aes-256-cts:v2,"
    "metadata_encryption=aes-256-xts,keydirectory=/metadata/vold/tb371fc/metadata_encryption,formattable"
)
physical_row = original_row.replace("/dev/block/loop6", "/dev/block/by-name/userdata", 1)
if args.variant == "normal":
    physical_row = physical_row.removesuffix(",formattable")
fstab_path = args.vendor / "etc/fstab.tb371fc"
if not fstab_path.samefile(args.vendor / "etc/fstab.qcom"):
    raise SystemExit("Vendor fstab aliases must reference the same original inode")
fstab_path.write_text(replace_once(fstab_path.read_text(), original_row, physical_row))

# Keep the already verified development PDB fixture. Its backing is temporary
# and this diagnostic accepts it only after identifying the physical data mount.
autoconfig = args.vendor / "bin/tb371fc-autoconfig.sh"
contents = autoconfig.read_text()
start = contents.index("pdb_has_scratch_data()\n{\n")
end = contents.index("\npdb_path_perms()", start)
contents = contents[:start] + """pdb_has_test_data()
{
    _data_source=$(awk '$2 == "/data" && $3 == "f2fs" {print $1; exit}' /proc/mounts) || return 1
    case "$_data_source" in /dev/block/dm-*) ;; *) return 1 ;; esac
    [ -e "/sys/class/block/${_data_source##*/}/slaves/sda15" ] || return 1
    grep -qx 'PARTNAME=userdata' /sys/class/block/sda15/uevent
}
""" + contents[end:]
contents = replace_once(
    contents,
    'pdb_has_scratch_data || { step_fail pdb "RAM data fixture not found"; return; }',
    'pdb_has_test_data || { step_fail pdb "test userdata mount not found"; return; }',
)
autoconfig.write_text(contents)
