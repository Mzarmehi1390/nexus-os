#!/usr/bin/env python3
"""Validate the committed Debian Trixie source-version lock against its manifest."""
from __future__ import annotations

import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "upstream/debian-source-packages.txt"
LOCK = ROOT / "upstream/locks/debian-trixie-amd64-source-lock.tsv"
EXPECTED_HEADER = ["requested_name", "source_package", "version", "directory"]


def fail(message: str) -> None:
    print(f"source-lock validation: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    expected = [
        line.split("#", 1)[0].strip()
        for line in MANIFEST.read_text(encoding="utf-8").splitlines()
        if line.split("#", 1)[0].strip()
    ]
    with LOCK.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != EXPECTED_HEADER:
            fail(f"unexpected columns: {reader.fieldnames!r}")
        rows = list(reader)

    names = [row["requested_name"] for row in rows]
    if len(names) != len(set(names)):
        fail("duplicate requested package names")
    if names != expected:
        missing = sorted(set(expected) - set(names))
        extra = sorted(set(names) - set(expected))
        fail(f"manifest mismatch; missing={missing}, extra={extra}, order_matches={names == expected}")
    for row in rows:
        if not all(row.get(key, "").strip() for key in EXPECTED_HEADER):
            fail(f"incomplete row for {row.get('requested_name', '<unknown>')}")
        if not row["directory"].startswith("pool/"):
            fail(f"invalid Debian pool directory for {row['requested_name']}")
    print(f"Validated {len(rows)} unique Debian Trixie amd64 source locks against the manifest.")


if __name__ == "__main__":
    main()
