#!/usr/bin/env python3
"""Prepare an isolated live-build tree for one desktop candidate profile.

The repository's active config tree is never modified. The destination must be
outside the repository and must not already contain files. Nexus Python
packages are staged from the canonical top-level nexus/ source tree; profiles
contain only profile-specific configuration and UI entrypoints.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

PACKAGE_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]*$")
PROFILE_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class ProfileError(ValueError):
    """Invalid profile or unsafe staging destination."""


def read_manifest(path: Path) -> list[str]:
    if not path.is_file():
        raise ProfileError(f"missing package manifest: {path}")
    packages: list[str] = []
    seen: set[str] = set()
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        value = raw.split("#", 1)[0].strip()
        if not value:
            continue
        if not PACKAGE_RE.fullmatch(value):
            raise ProfileError(f"invalid package token at {path}:{line_number}: {value!r}")
        if value in seen:
            raise ProfileError(f"duplicate package {value!r} at {path}:{line_number}")
        seen.add(value)
        packages.append(value)
    if not packages:
        raise ProfileError(f"package manifest is empty: {path}")
    return packages


def prepare_profile(repo_root: Path, profile: str, output: Path) -> Path:
    if not PROFILE_RE.fullmatch(profile):
        raise ProfileError(f"invalid profile name: {profile!r}")

    repo_root = repo_root.resolve(strict=True)
    source_config = repo_root / "config"
    source_auto = repo_root / "auto"
    source_nexus = repo_root / "nexus"
    build_script = repo_root / "scripts" / "build-iso.sh"
    profile_root = repo_root / "profiles" / profile
    manifest = profile_root / "packages.list.chroot"
    profile_overlay = profile_root / "includes.chroot"

    if not source_config.is_dir() or not source_auto.is_dir() or not build_script.is_file():
        raise ProfileError("repository is missing config/, auto/, or scripts/build-iso.sh")
    if not source_nexus.is_dir():
        raise ProfileError("repository is missing canonical nexus/ source tree")
    packages = read_manifest(manifest)
    if profile_overlay.exists() and not profile_overlay.is_dir():
        raise ProfileError(f"profile overlay must be a directory: {profile_overlay}")

    destination = output.expanduser().resolve()
    if destination == repo_root or repo_root in destination.parents:
        raise ProfileError("output must be outside the repository")
    if destination.exists():
        if not destination.is_dir() or any(destination.iterdir()):
            raise ProfileError("output must not exist or must be an empty directory")
    else:
        destination.mkdir(parents=True)

    try:
        shutil.copytree(source_auto, destination / "auto")
        shutil.copytree(
            source_config,
            destination / "config",
            ignore=lambda _directory, names: {"package-lists"} if "package-lists" in names else set(),
        )
        if profile_overlay.is_dir():
            shutil.copytree(
                profile_overlay,
                destination / "config" / "includes.chroot",
                dirs_exist_ok=True,
            )
        canonical_target = (
            destination / "config" / "includes.chroot"
            / "usr" / "lib" / "python3" / "dist-packages" / "nexus"
        )
        canonical_target.parent.mkdir(parents=True, exist_ok=True)
        if canonical_target.exists():
            raise ProfileError("profile overlay must not shadow the canonical Nexus Python package")
        shutil.copytree(source_nexus, canonical_target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

        autostart = (
            destination / "config" / "includes.chroot"
            / "etc" / "skel" / ".config" / profile / "autostart"
        )
        if autostart.is_file():
            autostart.chmod(autostart.stat().st_mode | 0o111)

        package_dir = destination / "config" / "package-lists"
        package_dir.mkdir(parents=True, exist_ok=True)
        (package_dir / f"nexus-{profile}.list.chroot").write_text(
            "# Generated from profiles/" + profile + "/packages.list.chroot\n"
            + "\n".join(packages) + "\n",
            encoding="utf-8",
        )
        scripts_dir = destination / "scripts"
        scripts_dir.mkdir()
        shutil.copy2(build_script, scripts_dir / "build-iso.sh")
        (destination / "NEXUS_BUILD_PROFILE").write_text(profile + "\n", encoding="utf-8")
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--profile", required=True, help="profile directory under profiles/")
    parser.add_argument("--output", required=True, type=Path, help="new/empty directory outside the repository")
    args = parser.parse_args()
    try:
        destination = prepare_profile(args.repo_root, args.profile, args.output)
    except (OSError, ProfileError) as exc:
        print(f"profile preparation failed: {exc}", file=sys.stderr)
        return 2
    print(f"Prepared {args.profile} profile at {destination}")
    print("Review the staged tree before running live-build.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
