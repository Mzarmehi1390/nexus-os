#!/usr/bin/env python3
"""Validate the live-build foundation before an image build starts.

The ISO pipeline previously discovered configuration problems only inside a
180-minute image build, and nothing kept the serial console arguments that the
boot evidence depends on. This tool checks the live-build configuration and the
declared install profile package lists up front and fails with the exact problem.

It validates configurable inputs, not the built image.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "live/auto/config"
DEFAULT_LISTS = ROOT / "config/package-lists"

PROFILES = ("nexus-desktop", "nexus-developer", "nexus-compatibility")
PROFILE_SUFFIX = ".list.chroot"
REQUIRED_FRAGMENTS = (
    "lb config noauto",
    "--distribution trixie",
    "--architecture amd64",
    "--apt-secure true",
    "--bootloaders",
    "grub-efi",
    "--archive-areas",
    "non-free-firmware",
    "--bootappend-live",
    "boot=live components",
)
# Serial console arguments are what make the boot milestone evidence possible.
REQUIRED_SERIAL_FRAGMENT = "console=ttyS0"


def fail(message: str) -> None:
    print(f"live foundation: {message}", file=sys.stderr)
    raise SystemExit(1)


def read_config(path: pathlib.Path) -> str:
    if not path.is_file():
        fail(f"live-build configuration not found: {path}")
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        fail(f"live-build configuration is empty: {path}")
    return text


def check_config(text: str) -> list[str]:
    problems = []
    for fragment in REQUIRED_FRAGMENTS:
        if fragment not in text:
            problems.append(f"configuration is missing {fragment!r}")
    if REQUIRED_SERIAL_FRAGMENT not in text:
        problems.append(
            "configuration is missing the serial console argument; boot milestone "
            "evidence cannot be captured"
        )
    elif "console=tty0" in text and text.index("console=tty0") > text.index(
        REQUIRED_SERIAL_FRAGMENT
    ):
        problems.append(
            "console=tty0 comes after the serial console; systemd and session "
            "services would not be captured"
        )
    return problems


def read_package_list(path: pathlib.Path) -> list[str]:
    if not path.is_file():
        fail(f"package list not found: {path}")
    names: list[str] = []
    for number, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        value = raw.split("#", 1)[0].strip()
        if not value:
            continue
        fields = value.split()
        if len(fields) != 1:
            fail(f"{path.name}:{number}: expected one package per line: {raw!r}")
        name = fields[0]
        if name.startswith(("/", ".")):
            fail(f"{path.name}:{number}: unexpected path entry: {raw!r}")
        if name in names:
            fail(f"{path.name}:{number}: duplicate package: {name}")
        names.append(name)
    if not names:
        fail(f"package list has no packages: {path.name}")
    return names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=pathlib.Path, default=DEFAULT_CONFIG)
    parser.add_argument("--package-lists", type=pathlib.Path, default=DEFAULT_LISTS)
    args = parser.parse_args(argv)

    config_text = read_config(args.config)
    problems = check_config(config_text)

    profile_packages: dict[str, list[str]] = {}
    for profile in PROFILES:
        path = args.package_lists / f"{profile}{PROFILE_SUFFIX}"
        profile_packages[profile] = read_package_list(path)

    installed = {name for names in profile_packages.values() for name in names}
    foundation_required = {"kde-plasma-desktop", "kwin-wayland", "sddm"}
    missing_foundation = sorted(foundation_required - installed)
    if missing_foundation:
        problems.append(
            f"no declared profile installs the desktop foundation: {missing_foundation}"
        )

    if problems:
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        fail(f"{len(problems)} live-build foundation problem(s)")

    for profile in PROFILES:
        print(f"{profile}: {len(profile_packages[profile])} declared packages")
    print(f"Unique declared packages: {len(installed)}")
    print(f"Serial console argument present: {REQUIRED_SERIAL_FRAGMENT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
