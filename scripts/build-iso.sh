#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

required_tools=(lb debootstrap xorriso mksquashfs grub-mkstandalone mcopy mkfs.vfat isohybrid)
for tool in "${required_tools[@]}"; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    printf 'Missing required build tool: %s\n' "$tool" >&2
    printf 'Install live-build, debootstrap, xorriso, squashfs-tools, grub-efi-amd64-bin, mtools, dosfstools, and syslinux-utils.\n' >&2
    exit 1
  fi
done

if [[ $EUID -eq 0 ]]; then
  printf 'Run this script as a normal user; it invokes sudo for the build.\n' >&2
  exit 1
fi

bash auto/config
sudo lb build

iso="$(find "$ROOT_DIR" -maxdepth 1 -type f -name '*.iso' -print -quit)"
if [[ -z "$iso" ]]; then
  printf 'Build finished but no ISO was produced.\n' >&2
  exit 1
fi

sha256sum "$iso" | tee "$iso.sha256"
printf 'Built image: %s\n' "$iso"
