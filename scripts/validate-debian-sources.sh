#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_LIST="$ROOT_DIR/upstream/debian-source-packages.txt"

if [[ ! -r /etc/os-release ]] || ! grep -q '^VERSION_CODENAME=trixie$' /etc/os-release; then
  echo "This validator must run inside Debian 13 (trixie)." >&2
  exit 2
fi

if ! grep -RqsE '^[[:space:]]*Types:.*deb-src|^[[:space:]]*deb-src[[:space:]]' \
    /etc/apt/sources.list /etc/apt/sources.list.d 2>/dev/null; then
  echo "No deb-src entries found in APT sources." >&2
  exit 2
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
mapfile -t packages < <(sed 's/#.*//' "$SOURCE_LIST" | awk 'NF {print $1}')

for package in "${packages[@]}"; do
  printf 'Checking Debian source package: %s ... ' "$package"
  if apt-cache showsrc "$package" >/dev/null 2>&1; then
    echo "available"
  else
    echo "missing"
    exit 1
  fi
done

echo "All ${#packages[@]} source package names resolve in Debian trixie."
