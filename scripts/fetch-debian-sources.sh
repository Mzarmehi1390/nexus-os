#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_LIST="$ROOT_DIR/upstream/debian-source-packages.txt"
OUTPUT_DIR="${1:-$ROOT_DIR/.cache/debian-sources}"

if [[ ! -f "$SOURCE_LIST" ]]; then
  echo "Missing source package manifest: $SOURCE_LIST" >&2
  exit 2
fi

if ! command -v apt-get >/dev/null || ! command -v apt-cache >/dev/null; then
  echo "apt-get and apt-cache are required." >&2
  exit 2
fi

if ! grep -RqsE '^[[:space:]]*Types:.*deb-src|^[[:space:]]*deb-src[[:space:]]' \
    /etc/apt/sources.list /etc/apt/sources.list.d 2>/dev/null; then
  echo "No deb-src entries found. Enable signed Debian trixie source repositories first." >&2
  exit 2
fi

mkdir -p "$OUTPUT_DIR"
mapfile -t packages < <(sed 's/#.*//' "$SOURCE_LIST" | awk 'NF {print $1}')

export DEBIAN_FRONTEND=noninteractive
apt-get update

for package in "${packages[@]}"; do
  echo "Checking source metadata: $package"
  if ! apt-cache showsrc "$package" >/dev/null 2>&1; then
    echo "No source package metadata found for: $package" >&2
    exit 1
  fi
done

(
  cd "$OUTPUT_DIR"
  apt-get source --download-only "${packages[@]}"
  # Cover every downloaded file, including .diff.gz and detached upstream signatures.
  find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 \
    | sort -z | xargs -0 -r sha256sum > SHA256SUMS
)

echo "Downloaded source archives and wrote $OUTPUT_DIR/SHA256SUMS"
echo "The Debian signed source indexes and each .dsc Checksums-Sha256 field provide upstream integrity."
