#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_LIST="$ROOT_DIR/upstream/debian-source-packages.txt"
OUTPUT_DIR="${1:-$ROOT_DIR/build/source-lock}"
LOCK_FILE="$OUTPUT_DIR/SOURCE-LOCK.json"
BINARY_MAP="$ROOT_DIR/build/source-coverage/BINARY-SOURCE-MAP.json"

if [[ ! -r "$SOURCE_LIST" ]]; then
  echo "Missing source package manifest: $SOURCE_LIST" >&2
  exit 2
fi
if ! command -v apt-cache >/dev/null || ! command -v python3 >/dev/null; then
  echo "apt-cache and python3 are required." >&2
  exit 2
fi
if [[ ! -r "$BINARY_MAP" ]]; then
  echo "Missing binary/source coverage map: $BINARY_MAP" >&2
  echo "Run scripts/resolve-binary-source-coverage.py before this resolver." >&2
  exit 2
fi
mkdir -p "$OUTPUT_DIR"

python3 - "$SOURCE_LIST" "$BINARY_MAP" "$LOCK_FILE" <<'PY'
from __future__ import annotations
import json
import pathlib
import re
import subprocess
import sys

manifest, binary_map_path, output = map(pathlib.Path, sys.argv[1:])
binary_map = json.loads(binary_map_path.read_text(encoding="utf-8"))
preferred: dict[str, set[str]] = {}
for item in binary_map["packages"]:
    preferred.setdefault(item["source_package"], set()).add(item["resolved_source_version"])

def parse_fields(paragraph: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    current = None
    for line in paragraph.splitlines():
        if line.startswith((" ", "\t")) and current:
            fields[current] += "\n" + line[1:]
        elif ": " in line:
            current, value = line.split(": ", 1)
            fields[current] = value
    return fields

names = [
    line.split("#", 1)[0].strip()
    for line in manifest.read_text(encoding="utf-8").splitlines()
]
names = [name for name in names if name]
rows = []
for requested in names:
    raw = subprocess.check_output(
        ["apt-cache", "showsrc", requested],
        text=True,
        stderr=subprocess.PIPE,
    )
    paragraphs = [parse_fields(p) for p in re.split(r"\n\s*\n", raw.strip()) if p.strip()]
    if not paragraphs:
        raise SystemExit(f"empty source metadata for {requested}")
    source = (paragraphs[0].get("Package") or paragraphs[0].get("Source") or requested).split()[0]
    versions = preferred.get(source, set())
    if len(versions) > 1:
        raise SystemExit(f"binary profiles disagree on source version for {source}: {sorted(versions)}")
    required = next(iter(versions)) if versions else None
    selected = next((p for p in paragraphs if p.get("Version") == required), None) if required else None
    if required and selected is None:
        available = sorted({p.get("Version", "") for p in paragraphs})
        raise SystemExit(
            f"binary map requires {source}={required}, but {requested} metadata has {available}"
        )
    selected = selected or paragraphs[0]
    version = selected.get("Version", "")
    if not version:
        raise SystemExit(f"missing Version for {requested}")
    rows.append({
        "requested_name": requested,
        "source_package": source,
        "version": version,
        "maintainer": selected.get("Maintainer", ""),
        "directory": selected.get("Directory", ""),
    })

document = {
    "schema_version": 1,
    "distribution": "Debian 13 (trixie)",
    "architecture_scope": ["amd64"],
    "resolution_basis": "APT source metadata; exact versions selected from signed binary/source indexes where packages are used",
    "package_count": len(rows),
    "packages": rows,
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Wrote {len(rows)} exact source package versions to {output}")
PY
sha256sum "$LOCK_FILE" | tee "$OUTPUT_DIR/SHA256SUMS"
