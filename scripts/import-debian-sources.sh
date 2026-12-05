#!/usr/bin/env bash
set -Eeuo pipefail

ARCHIVE_DIR="${1:-build/source-archives}"
OUTPUT_DIR="${2:-build/imported-sources}"
EXPECTED_DSC_COUNT="${3:-39}"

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

echo "Source extraction completed. Report: $REPORT"
