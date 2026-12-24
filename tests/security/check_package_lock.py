#!/usr/bin/env python3
"""Verify that an installed package manifest matches config/base/packages.lock.

Usage: check_package_lock.py <package-manifest.txt> <packages.lock>
"""
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    manifest_path, lock_path = Path(sys.argv[1]), Path(sys.argv[2])
    lock = {}
    for line in lock_path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" not in line:
            print(f"FAIL: malformed lock line: {line}")
            return 1
        pkg, ver = line.split("=", 1)
        lock[pkg] = ver

    installed = {}
    for line in manifest_path.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            print(f"FAIL: malformed manifest line: {line}")
            return 1
        installed[parts[0]] = parts[1]

    missing = sorted(set(lock) - set(installed))
    extra = sorted(set(installed) - set(lock))
    wrong = sorted(p for p in set(lock) & set(installed) if lock[p] != installed[p])

    for p in missing:
        print(f"FAIL: locked package not installed: {p}={lock[p]}")
    for p in extra:
        print(f"FAIL: installed package not in lock: {p}={installed[p]}")
    for p in wrong:
        print(f"FAIL: version mismatch: {p} lock={lock[p]} installed={installed[p]}")
    if missing or extra or wrong:
        print(f"\nPACKAGE LOCK CHECK FAIL: {len(missing)} missing, {len(extra)} extra, {len(wrong)} mismatched")
        return 1
    print(f"PACKAGE LOCK CHECK PASS: {len(lock)} packages match config/base/packages.lock")
    return 0


if __name__ == "__main__":
    sys.exit(main())
