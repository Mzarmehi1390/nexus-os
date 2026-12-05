#!/usr/bin/env python3
"""Verify acquired Debian source archives against the committed source lock."""
from __future__ import annotations

import argparse
import csv
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCK = ROOT / "upstream/locks/debian-trixie-amd64-source-lock.tsv"


def fail(message: str) -> None:
    print(f"source archive verification: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=pathlib.Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    sums_file = directory / "SHA256SUMS"
    if not directory.is_dir() or not sums_file.is_file():
        fail("source directory or SHA256SUMS is missing")

    expected_sources: set[str] = set()
    with LOCK.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            expected_sources.add(row["source_package"])
    if len(expected_sources) != 53:
        fail(f"expected 53 unique source names in lock, found {len(expected_sources)}")

    checked: set[str] = set()
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-fA-F]{64})  (.+)", line)
        if not match:
            fail(f"malformed checksum line: {line!r}")
        digest, relative = match.groups()
        path = (directory / relative).resolve()
        if path.parent != directory or not path.is_file():
            fail(f"missing or unsafe checksum target: {relative}")
        if relative in checked:
            fail(f"duplicate checksum entry: {relative}")
        checked.add(relative)
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual.lower() != digest.lower():
            fail(f"SHA-256 mismatch: {relative}")

    if not checked:
        fail("SHA256SUMS is empty")

    dsc_files = sorted(directory.glob("*.dsc"))
    found_sources: set[str] = set()
    for dsc in dsc_files:
        source_line = next(
            (line for line in dsc.read_text(encoding="utf-8", errors="replace").splitlines()
             if line.startswith("Source: ")),
            None,
        )
        if source_line is None:
            fail(f"missing Source field in {dsc.name}")
        source_name = source_line.removeprefix("Source: ").split()[0]
        if source_name in found_sources:
            fail(f"duplicate .dsc for source package {source_name}")
        found_sources.add(source_name)

    missing = sorted(expected_sources - found_sources)
    extra = sorted(found_sources - expected_sources)
    if missing or extra:
        fail(f".dsc source set mismatch; missing={missing}, extra={extra}")
    print(f"Verified {len(checked)} SHA-256 entries and all {len(found_sources)} locked source descriptors.")


if __name__ == "__main__":
    main()
