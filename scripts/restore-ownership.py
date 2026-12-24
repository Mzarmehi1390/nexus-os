#!/usr/bin/env python3
"""Replay Debian package file ownership into a rootfs (for unprivileged builds).

The normal build runs as root and does not need this script. In a constrained
unprivileged build (no mapped groups), files are extracted with one UID. Run
this inside a fakeroot session before mke2fs so the ext4 image gets the correct
numeric owners from the original .deb archives.

Usage: restore-ownership.py <rootfs> <debs-dir>
"""
import os
import subprocess
import sys
import tarfile
from pathlib import Path


def chown_path(path: Path, uid: int, gid: int) -> None:
    try:
        if path.is_symlink():
            os.lchown(path, uid, gid)
        else:
            os.chown(path, uid, gid)
    except FileNotFoundError:
        pass


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    rootfs = Path(sys.argv[1]).resolve()
    debs = sorted(Path(sys.argv[2]).glob("*.deb"))
    if not debs:
        raise SystemExit(f"no .deb files found in {sys.argv[2]}")

    # Default everything to root:root, then apply package ownership.
    for dirpath, dirnames, filenames in os.walk(rootfs):
        dp = Path(dirpath)
        chown_path(dp, 0, 0)
        for name in dirnames + filenames:
            chown_path(dp / name, 0, 0)

    # Paths created by maintainer scripts (not owned from package tar entries)
    # that Debian normally chowns during postinst. Reproduce that ownership.
    for rel, uid, gid in (
        ("etc/shadow", 0, 42),
        ("etc/gshadow", 0, 42),
        ("var/mail", 0, 8),
    ):
        chown_path(rootfs / rel, uid, gid)

    applied = 0
    for deb in debs:
        proc = subprocess.Popen(
            ["dpkg-deb", "--fsys-tarfile", str(deb)],
            stdout=subprocess.PIPE,
        )
        assert proc.stdout is not None
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as tf:
                for member in tf:
                    name = member.name
                    while name.startswith("./"):
                        name = name[2:]
                    name = name.lstrip("/")
                    if not name:
                        continue
                    target = rootfs / name
                    if target.exists() or target.is_symlink():
                        chown_path(target, member.uid, member.gid)
                        applied += 1
        finally:
            proc.stdout.close()
            rc = proc.wait()
        if rc != 0:
            raise SystemExit(f"dpkg-deb failed for {deb}: {rc}")
    print(f"restore-ownership: applied {applied} ownership entries from {len(debs)} packages")


if __name__ == "__main__":
    main()
