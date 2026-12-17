#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK_FILE="$ROOT_DIR/upstream/locks/debian-trixie-amd64-source-lock.tsv"
OUTPUT_DIR="${1:-$ROOT_DIR/.cache/debian-sources}"

if [[ ! -f "$LOCK_FILE" ]]; then
  echo "Missing source version lock: $LOCK_FILE" >&2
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
mapfile -t packages < <(awk -F '\t' 'NR > 1 && NF == 4 {print $2 "=" $3}' "$LOCK_FILE")
if [[ "${#packages[@]}" -eq 0 ]]; then
  echo "No pinned source packages found in $LOCK_FILE" >&2
  exit 2
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update

for package in "${packages[@]}"; do
  echo "Checking pinned source metadata: $package"
  metadata="$(apt-cache showsrc "${package%%=*}")"
  if ! grep -Fq "Version: ${package#*=}" <<< "$metadata"; then
    echo "Pinned source version is unavailable: $package" >&2
    exit 1
  fi
done

(
  cd "$OUTPUT_DIR"
  # Force source-name lookup: a binary package can share a name with a different source package.
  # Without --only-source, APT may select that binary package\x27s source instead of the pinned source.
  apt-get source --only-source --download-only "${packages[@]}"
  # Cover every downloaded file, including .diff.gz and detached upstream signatures.
  find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 \
    | sort -z | xargs -0 -r sha256sum > SHA256SUMS
)

echo "Downloaded source archives and wrote $OUTPUT_DIR/SHA256SUMS"
echo "The Debian signed source indexes and each .dsc Checksums-Sha256 field provide upstream integrity."
