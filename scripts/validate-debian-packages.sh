#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export DEBIAN_FRONTEND=noninteractive

if [[ ! -r /etc/os-release ]] || ! grep -q '^VERSION_CODENAME=trixie$' /etc/os-release; then
  echo "This validator must run inside Debian 13 (trixie)." >&2
  exit 2
fi

mapfile -t packages < <(
  find "$ROOT_DIR/config/package-lists" -maxdepth 1 -type f -name '*.list.chroot' -print0 |
    sort -z |
    xargs -0 cat |
    sed 's/#.*//' |
    awk 'NF { print $1 }' |
    sort -u
)

if (("${#packages[@]}" == 0)); then
  echo "No package names found." >&2
  exit 2
fi

echo "Refreshing signed Debian package indexes..."
apt-get update

echo "Resolving ${#packages[@]} packages from Debian trixie..."
apt-get install --yes --no-install-recommends --simulate "${packages[@]}"

echo "Package resolution passed. This did not install packages or build an ISO."
