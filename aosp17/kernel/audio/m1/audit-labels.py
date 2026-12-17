import ctypes as C
import errno
import os
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
if root.name != "vendor":
    raise SystemExit("Expected an isolated vendor directory")
attr = "security.selinux"
stage = len(sys.argv) == 3

if stage:
    class Option(C.Structure):
        _fields_ = [("type", C.c_int), ("value", C.c_char_p)]
    lib = C.CDLL("libselinux.so.1", use_errno=True)
    lib.selabel_open.argtypes = [C.c_uint, C.POINTER(Option), C.c_uint]
    lib.selabel_open.restype = C.c_void_p
    lib.selabel_lookup_raw.argtypes = [C.c_void_p, C.POINTER(C.c_char_p), C.c_char_p, C.c_int]
    lib.selabel_lookup_raw.restype = C.c_int
    lib.freecon.argtypes = [C.c_char_p]
    lib.selabel_close.argtypes = [C.c_void_p]
    options = Option(3, os.fsencode(sys.argv[2]))
    handle = lib.selabel_open(0, C.byref(options), 1)
    if not handle:
        raise OSError(C.get_errno(), "Cannot open platform and vendor file contexts")

def paths():
    for folder, dirs, files in os.walk(root, followlinks=False):
        p = pathlib.Path(folder)
        yield p
        yield from (p / file for file in sorted(files))
        yield from (p / directory for directory in sorted(dirs) if (p / directory).is_symlink())

total = missing = 0
for p in paths():
    total += 1
    try:
        label = os.getxattr(p, attr, follow_symlinks=False)
    except OSError as error:
        if error.errno != errno.ENODATA:
            raise
        label = b""
    if label and b":unlabeled:" not in label:
        continue
    missing += 1
    target = pathlib.PurePosixPath("/vendor", p.relative_to(root))
    if not stage:
        print("unlabeled", target)
        continue
    context = C.c_char_p()
    if lib.selabel_lookup_raw(handle, C.byref(context), os.fsencode(target), p.lstat().st_mode):
        raise OSError(C.get_errno(), f"No Android label for {target}")
    label = context.value
    if not label or b":unlabeled:" in label:
        raise ValueError(f"Invalid Android label for {target}")
    os.setxattr(p, attr, label, follow_symlinks=False)
    lib.freecon(context)
    print("label", target, label.decode())

print(f"entries={total} {'labeled' if stage else 'unlabeled'}={missing}")
if stage:
    lib.selabel_close(handle)
elif missing:
    raise SystemExit(1)
