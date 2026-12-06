#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_LIST="$ROOT_DIR/upstream/debian-source-packages.txt"
OUTPUT_DIR="${1:-$ROOT_DIR/build/source-lock}"
LOCK_FILE="$OUTPUT_DIR/SOURCE-LOCK.json"
BINARY_MAP="$ROOT_DIR/build/source-coverage/BINARY-SOURCE-MAP.json"

if [[ ! -r "$SOURCE_LIST" || ! -r "$BINARY_MAP" ]]; then
  echo "Missing source manifest or binary/source coverage map." >&2
  exit 2
fi
if ! command -v apt-cache >/dev/null || ! command -v python3 >/dev/null; then
  echo "apt-cache and python3 are required." >&2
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

def parse_fields(paragraph: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    current = None
    for line in paragraph.splitlines():
        if line.startswith((" ", "\\t")) and current:
            fields[current] += "\\n" + line[1:]
        elif ": " in line:
            current, value = line.split(": ", 1)
            fields[current] = value
    return fields

def source_paragraphs(name: str) -> list[dict[str, str]]:
    raw = subprocess.check_output(
        ["apt-cache", "showsrc", name], text=True, stderr=subprocess.PIPE
    )
    return [parse_fields(p) for p in re.split(r"\\n\\s*\\n", raw.strip()) if p.strip()]

# The binary map is authoritative for the complete selected install closures.
# The explicit source manifest is retained as an additional foundation input.
by_source: dict[str, dict] = {}
for item in binary_map["packages"]:
    source = item["source_package"]
    record = by_source.setdefault(source, {
        "source_package": source, "versions": set(), "profiles": set(),
        "binary_packages": set(), "requested_names": set(),
    })
    record["versions"].add(item["resolved_source_version"])
    record["profiles"].add(item["profile"])
    record["binary_packages"].add(item["binary_package"])

manifest_names = [
    line.split("#", 1)[0].strip()
    for line in manifest.read_text(encoding="utf-8").splitlines()
]
for requested in (name for name in manifest_names if name):
    paragraphs = source_paragraphs(requested)
    if not paragraphs:
        raise SystemExit(f"empty source metadata for explicit source {requested}")
    source = (paragraphs[0].get("Package") or paragraphs[0].get("Source") or requested).split()[0]
    record = by_source.setdefault(source, {
        "source_package": source, "versions": set(), "profiles": set(),
        "binary_packages": set(), "requested_names": set(),
    })
    record["requested_names"].add(requested)
    # Only use current source metadata as the pin for manifest-only entries.
    if not record["versions"]:
        record["versions"].add(paragraphs[0].get("Version", ""))

rows = []
for source, record in sorted(by_source.items()):
    versions = {v for v in record["versions"] if v}
    if len(versions) != 1:
        raise SystemExit(f"conflicting or missing source versions for {source}: {sorted(versions)}")
    required = next(iter(versions))
    paragraphs = source_paragraphs(source)
    selected = next((p for p in paragraphs if p.get("Version") == required), None)
    if selected is None:
        available = sorted({p.get("Version", "") for p in paragraphs})
        raise SystemExit(f"binary map requires {source}={required}, but metadata has {available}")
    rows.append({
        "source_package": source,
        "version": required,
        "maintainer": selected.get("Maintainer", ""),
        "directory": selected.get("Directory", ""),
        "profiles": sorted(record["profiles"]),
        "binary_packages": sorted(record["binary_packages"]),
        "requested_names": sorted(record["requested_names"]),
        "used_by_binary_profiles": bool(record["binary_packages"]),
    })

document = {
    "schema_version": 2,
    "distribution": "Debian 13 (trixie)",
    "architecture_scope": ["amd64"],
    "resolution_basis": "Union of explicit foundation sources and exact source versions resolved from signed APT binary/source indexes for selected install closures; Recommends and Suggests excluded",
    "binary_source_package_count": len({r["source_package"] for r in binary_map["packages"]}),
    "package_count": len(rows),
    "packages": rows,
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
print(f"Wrote {len(rows)} exact source package versions ({document['binary_source_package_count']} from binary closures) to {output}")
PY
sha256sum "$LOCK_FILE" | tee "$OUTPUT_DIR/SHA256SUMS"
