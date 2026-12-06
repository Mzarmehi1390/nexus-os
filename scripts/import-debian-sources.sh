#!/usr/bin/env bash
set -Eeuo pipefail

ARCHIVE_DIR="${1:-build/source-archives}"
OUTPUT_DIR="${2:-build/imported-sources}"
EXPECTED_DSC_COUNT="${3:-74}"

if ! command -v dpkg-source >/dev/null 2>&1; then
  echo "ERROR: dpkg-source is required (install dpkg-dev)." >&2
  exit 2
fi
if [[ ! -f "$ARCHIVE_DIR/SHA256SUMS" ]]; then
  echo "ERROR: $ARCHIVE_DIR/SHA256SUMS not found." >&2
  exit 2
fi

(
  cd "$ARCHIVE_DIR"
  sha256sum --check --strict SHA256SUMS
)

mapfile -t DSC_FILES < <(find "$ARCHIVE_DIR" -maxdepth 1 -type f -name '*.dsc' -print | sort)
if [[ "${#DSC_FILES[@]}" -ne "$EXPECTED_DSC_COUNT" ]]; then
  echo "ERROR: expected $EXPECTED_DSC_COUNT Debian source descriptors, found ${#DSC_FILES[@]}." >&2
  exit 1
fi

mkdir -p "$OUTPUT_DIR"
REPORT="$OUTPUT_DIR/EXTRACTION-REPORT.txt"
{
  echo "Nexus OS Debian source extraction report"
  echo "Input archive directory: $ARCHIVE_DIR"
  echo "Expected descriptors: $EXPECTED_DSC_COUNT"
  echo "Extracted descriptors: ${#DSC_FILES[@]}"
  echo "Extraction tool: dpkg-source -x"
  echo
} > "$REPORT"

for dsc in "${DSC_FILES[@]}"; do
  filename="$(basename "$dsc")"
  target="${filename%.dsc}"
  dest="$OUTPUT_DIR/$target"
  if [[ -e "$dest" ]]; then
    echo "ERROR: refusing to overwrite $dest" >&2
    exit 1
  fi
  echo "Extracting $filename"
  dpkg-source -x "$dsc" "$dest"
  printf '%s -> %s\n' "$filename" "$target" >> "$REPORT"
done

{
  echo
  echo "Extracted source directories: $(find "$OUTPUT_DIR" -mindepth 1 -maxdepth 1 -type d | wc -l)"
  echo "Source descriptor SHA-256:"
  while IFS= read -r dsc; do sha256sum "$dsc"; done < <(printf '%s\n' "${DSC_FILES[@]}")
} >> "$REPORT"

cat > "$OUTPUT_DIR/build-provenance.py" <<'PY'
#!/usr/bin/env python3
import email.parser
import json
import pathlib
import sys

archive = pathlib.Path(sys.argv[1])
output = pathlib.Path(sys.argv[2])
records = []
license_lines = ["Nexus OS upstream license-file presence audit", ""]
for dsc in sorted(archive.glob("*.dsc")):
    fields = email.parser.Parser().parsestr(dsc.read_text(errors="replace"))
    # Debian source descriptors normally carry Source/Version, but tolerate
    # omitted Source by deriving the source name and version from filename.
    stem_parts = dsc.stem.split("_", 1)
    filename_source = stem_parts[0] if stem_parts else ""
    filename_version = stem_parts[1] if len(stem_parts) == 2 else ""
    source_field = (fields.get("Source") or fields.get("Package") or "").split()
    source = source_field[0] if source_field else filename_source
    version = fields.get("Version") or filename_version
    directory = output / dsc.stem
    copyright_file = directory / "debian" / "copyright"
    license_lines.append(
        f"{source} {version}: " +
        (f"FOUND ({copyright_file.relative_to(output)})" if copyright_file.is_file()
         else "MISSING debian/copyright")
    )
    records.append({
        "source_package": source,
        "version": version,
        "descriptor": dsc.name,
        "descriptor_sha256": __import__("hashlib").sha256(dsc.read_bytes()).hexdigest(),
        "extracted_directory": dsc.stem,
        "debian_copyright_present": copyright_file.is_file(),
    })

expected_count = int(sys.argv[3]) if len(sys.argv) > 3 else 74
if len(records) != expected_count:
    raise SystemExit(f"Expected {expected_count} provenance records, found {len(records)}")
if any(not r["source_package"] or not r["version"] for r in records):
    missing = [r["descriptor"] for r in records if not r["source_package"] or not r["version"]]
    raise SystemExit("Unable to recover source name/version for: " + ", ".join(missing))

(output / "SOURCE-PROVENANCE.json").write_text(
    json.dumps({"schema_version": 1, "source_count": len(records),
                "sources": records}, indent=2) + "\n"
)
(output / "LICENSE-AUDIT.txt").write_text("\n".join(license_lines) + "\n")
print(f"Wrote provenance for {len(records)} Debian source packages")
PY
python3 "$OUTPUT_DIR/build-provenance.py" "$ARCHIVE_DIR" "$OUTPUT_DIR" "$EXPECTED_DSC_COUNT"
rm "$OUTPUT_DIR/build-provenance.py"

echo "Source extraction completed. Report: $REPORT"
