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


def sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_dsc_checksums(dsc: pathlib.Path) -> list[tuple[str, int, str]]:
    """Read the RFC822 Checksums-Sha256 field from a Debian .dsc."""
    lines = dsc.read_text(encoding="utf-8", errors="strict").splitlines()
    in_field = False
    entries: list[tuple[str, int, str]] = []
    for line in lines:
        if line.startswith((" ", "\t")):
            if in_field:
                fields = line.split()
                if len(fields) != 3:
                    fail(f"malformed Checksums-Sha256 entry in {dsc.name}: {line!r}")
                digest, size_text, filename = fields
                if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
                    fail(f"invalid SHA-256 digest in {dsc.name}: {digest!r}")
                if not size_text.isdecimal():
                    fail(f"invalid file size in {dsc.name}: {size_text!r}")
                if pathlib.PurePosixPath(filename).name != filename or filename in {".", ".."}:
                    fail(f"unsafe filename in {dsc.name}: {filename!r}")
                entries.append((digest.lower(), int(size_text), filename))
            continue
        in_field = line.startswith("Checksums-Sha256:")
    if not entries:
        fail(f"missing or empty Checksums-Sha256 field in {dsc.name}")
    names = [entry[2] for entry in entries]
    if len(names) != len(set(names)):
        fail(f"duplicate filename in Checksums-Sha256 field of {dsc.name}")
    return entries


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
        for row in csv.DictReader(stream, delimiter="\\t"):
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
        if sha256_file(path) != digest.lower():
            fail(f"SHA-256 mismatch: {relative}")

    if not checked:
        fail("SHA256SUMS is empty")

    dsc_files = sorted(directory.glob("*.dsc"))
    found_sources: set[str] = set()
    verified_dsc_payloads = 0
    for dsc in dsc_files:
        source_line = next(
            (line for line in dsc.read_text(encoding="utf-8", errors="strict").splitlines()
             if line.startswith("Source: ")),
            None,
        )
        if source_line is None:
            fail(f"missing Source field in {dsc.name}")
        source_name = source_line.removeprefix("Source: ").split()[0]
        if source_name in found_sources:
            fail(f"duplicate .dsc for source package {source_name}")
        found_sources.add(source_name)

        for digest, expected_size, filename in read_dsc_checksums(dsc):
            payload = (directory / filename).resolve()
            if payload.parent != directory or not payload.is_file():
                fail(f"missing or unsafe .dsc payload {filename!r} referenced by {dsc.name}")
            if payload.stat().st_size != expected_size:
                fail(f"size mismatch for {filename!r} referenced by {dsc.name}")
            if sha256_file(payload) != digest:
                fail(f"Debian .dsc SHA-256 mismatch for {filename!r} referenced by {dsc.name}")
            verified_dsc_payloads += 1

    missing = sorted(expected_sources - found_sources)
    extra = sorted(found_sources - expected_sources)
    if missing or extra:
        fail(f".dsc source set mismatch; missing={missing}, extra={extra}")
    print(
        f"Verified {len(checked)} local SHA-256 entries, "
        f"{verified_dsc_payloads} .dsc payload checksums, "
        f"and all {len(found_sources)} locked source descriptors."
    )


if __name__ == "__main__":
    main()
