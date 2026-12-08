#!/usr/bin/env python3
"""Materialize the machine-resolved Debian source lock as the acquisition TSV."""
from __future__ import annotations

import csv
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE_LOCK = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/source-lock/SOURCE-LOCK.json"
OUTPUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "build/debian-trixie-amd64-source-lock.tsv"

document = json.loads(SOURCE_LOCK.read_text(encoding="utf-8"))
packages = document.get("packages")
if not isinstance(packages, list) or not packages:
    raise SystemExit("source lock has no package records")
if document.get("package_count") != len(packages):
    raise SystemExit("source lock package_count does not match packages array")
if document.get("distribution") != "Debian 13 (trixie)":
    raise SystemExit("unexpected distribution in source lock")
if document.get("architecture_scope") != ["amd64"]:
    raise SystemExit("unexpected architecture scope; this materializer currently targets amd64")

seen: set[str] = set()
rows: list[tuple[str, str, str, str]] = []
for item in packages:
    source = item.get("source_package", "").strip()
    version = item.get("version", "").strip()
    directory = item.get("directory", "").strip()
    requested = ";".join(sorted(set(item.get("requested_names") or []))) or source
    if not source or not version or not directory:
        raise SystemExit(f"incomplete source-lock record: {item!r}")
    if source in seen:
        raise SystemExit(f"duplicate source package in lock: {source}")
    if directory.startswith("/") or ".." in pathlib.PurePosixPath(directory).parts:
        raise SystemExit(f"unsafe Debian pool directory for {source}: {directory}")
    seen.add(source)
    rows.append((requested, source, version, directory))

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=OUTPUT.parent, delete=False) as stream:
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(("requested_name", "source_package", "version", "directory"))
    writer.writerows(sorted(rows, key=lambda row: row[1]))
    temporary = pathlib.Path(stream.name)
temporary.replace(OUTPUT)
# The next CI step runs outside the root-owned resolver container.
# Publish the generated lock as a normal read-only input for the runner.
OUTPUT.chmod(0o644)
print(f"Materialized {len(rows)} exact source package pins to {OUTPUT}")
