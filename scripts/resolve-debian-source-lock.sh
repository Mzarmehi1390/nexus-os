#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_LIST="$ROOT_DIR/upstream/debian-source-packages.txt"
OUTPUT_DIR="${1:-$ROOT_DIR/build/source-lock}"
LOCK_FILE="$OUTPUT_DIR/SOURCE-LOCK.json"

if [[ ! -r "$SOURCE_LIST" ]]; then
  echo "Missing source package manifest: $SOURCE_LIST" >&2
  exit 2
fi
if ! command -v apt-cache >/dev/null || ! command -v python3 >/dev/null; then
  echo "apt-cache and python3 are required." >&2
  exit 2
fi
mkdir -p "$OUTPUT_DIR"
mapfile -t packages < <(sed 's/#.*//' "$SOURCE_LIST" | awk 'NF {print $1}')
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT

for package in "${packages[@]}"; do
  metadata="$(apt-cache showsrc "$package")" || {
    echo "Missing source metadata for $package" >&2
    exit 1
  }
  PACKAGE_NAME="$package" python3 -c '
import os, sys
text = sys.stdin.read()
paragraphs = [p for p in text.split("\n\n") if p.strip()]
if not paragraphs:
    raise SystemExit("empty apt-cache showsrc output")
fields = {}
for line in paragraphs[0].splitlines():
    if line.startswith(" ") and current:
        fields[current] += "\n" + line[1:]
    elif ": " in line:
        current, value = line.split(": ", 1)
        fields[current] = value
source = fields.get("Package") or fields.get("Source") or os.environ["PACKAGE_NAME"]
source = source.split()[0]
version = fields.get("Version", "")
if not version:
    raise SystemExit("missing Version for " + os.environ["PACKAGE_NAME"])
print("\t".join((source, version, fields.get("Maintainer", ""), fields.get("Directory", ""))))
' <<< "$metadata" >> "$tmp"
done

python3 - "$SOURCE_LIST" "$tmp" "$LOCK_FILE" <<'PY'
import json, pathlib, sys
manifest, rows_file, output = map(pathlib.Path, sys.argv[1:])
names = [line.split("#", 1)[0].strip() for line in manifest.read_text().splitlines()]
names = [name for name in names if name]
rows = []
for name, line in zip(names, rows_file.read_text().splitlines(), strict=True):
    source, version, maintainer, directory = line.split("\t", 3)
    rows.append({
        "requested_name": name,
        "source_package": source,
        "version": version,
        "maintainer": maintainer,
        "directory": directory
    })
document = {
    "schema_version": 1,
    "distribution": "Debian 13 (trixie)",
    "architecture_scope": ["amd64"],
    "resolution_basis": "APT source metadata from configured signed Debian repositories",
    "package_count": len(rows),
    "packages": rows
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
print(f"Wrote {len(rows)} exact source package versions to {output}")
PY
sha256sum "$LOCK_FILE" | tee "$OUTPUT_DIR/SHA256SUMS"
