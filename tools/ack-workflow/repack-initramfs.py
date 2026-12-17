#!/usr/bin/env python3
"""Repack an initramfs cpio.gz, swapping in module files, preserving every
other member's path, type and mode, and keeping the original generator
(gen_init_cpio with -t 0) so timestamps stay zeroed."""
import argparse
import os
import shutil
import stat as statmod
import subprocess
import sys
import tempfile


def build_listing(root, out_path):
    entries = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(dirnames):
            full = os.path.join(dirpath, name)
            rel = "/" + os.path.relpath(full, root)
            st = os.lstat(full)
            entries.append(("dir", rel, oct(st.st_mode & 0o7777)[2:], None))
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = "/" + os.path.relpath(full, root)
            st = os.lstat(full)
            mode = "%04o" % (st.st_mode & 0o7777)
            if os.path.islink(full):
                raise SystemExit(f"symlink not supported by this listing: {rel}")
            if os.path.isdir(full):
                continue
            if os.path.isfile(full):
                entries.append(("file", rel, mode, full))
            elif statmod.S_ISCHR(st.st_mode) or statmod.S_ISBLK(st.st_mode):
                kind = "c" if statmod.S_ISCHR(st.st_mode) else "b"
                entries.append(("nod", rel, mode, (kind, os.major(st.st_rdev), os.minor(st.st_rdev))))
            else:
                raise SystemExit(f"cannot classify {rel}")
    entries.sort(key=lambda e: e[1])
    lines = []
    for kind, rel, mode, extra in entries:
        if kind == "dir":
            lines.append(f"dir {rel} {mode} 0 0")
        elif kind == "file":
            lines.append(f"file {rel} {extra} {mode} 0 0")
        else:
            k, maj, minr = extra
            lines.append(f"nod {rel} {mode} 0 0 {k} {maj} {minr}")
    with open(out_path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return len(entries)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old", help="source initramfs.cpio.gz")
    ap.add_argument("gen_init_cpio", help="path to gen_init_cpio")
    ap.add_argument("out", help="destination initramfs.cpio.gz")
    ap.add_argument("--replace", action="append", default=[], metavar="DEST=SRC")
    ap.add_argument("--add-executable", action="append", default=[], metavar="DEST=SRC")
    args = ap.parse_args()

    staging = tempfile.mkdtemp(prefix="p095-initramfs-")
    try:
        with open(args.old, "rb") as src:
            gz = subprocess.Popen(["gzip", "-dc"], stdin=src, stdout=subprocess.PIPE)
            rc = subprocess.call(["cpio", "--quiet", "-idm", "--no-absolute-filenames"],
                                 cwd=staging, stdin=gz.stdout)
            gz.wait()
        if rc != 0:
            raise SystemExit(f"cpio extract rc={rc}")

        for spec, executable in ([(spec, False) for spec in args.replace] +
                                 [(spec, True) for spec in args.add_executable]):
            dest_rel, src_path = spec.split("=", 1)
            dest = os.path.join(staging, dest_rel.lstrip("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if executable and os.path.lexists(dest):
                raise SystemExit(f"executable already exists: {dest_rel}")
            default_mode = 0o755 if executable else 0o644
            mode = statmod.S_IMODE(os.stat(dest).st_mode) if os.path.exists(dest) else default_mode
            shutil.copyfile(src_path, dest)
            os.chmod(dest, mode)
            print(f"replaced {dest_rel} <- {src_path} "
                  f"({os.path.getsize(src_path)} bytes, mode {mode:o})")

        listing = os.path.join(staging, "..", os.path.basename(staging) + ".files")
        count = build_listing(staging, listing)
        print(f"listing entries: {count}")

        with open(args.out, "wb") as out:
            gen = subprocess.Popen([args.gen_init_cpio, "-t", "0", listing], stdout=subprocess.PIPE)
            gz = subprocess.Popen(["gzip", "-n", "-9"], stdin=gen.stdout, stdout=out)
            gen.stdout.close()
            gz.wait()
            gen.wait()
        if gen.returncode or gz.returncode:
            raise SystemExit(f"gen rc={gen.returncode} gzip rc={gz.returncode}")
        print(f"wrote {args.out} ({os.path.getsize(args.out)} bytes)")
        os.unlink(listing)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


if __name__ == "__main__":
    main()
