#!/usr/bin/env bash
# Create the root ext4 filesystem image from the configured rootfs.
# Usage: make-rootfs-ext4.sh <rootfs> <rootfs.ext4> <size-mb> [debs-dir]
# Run as root for normal builds. For unprivileged builds, run this script under
# fakeroot and pass the directory with the installed .deb archives.
# shellcheck shell=bash
set -euo pipefail

ROOTFS="${1:?rootfs}"
OUT="${2:?output ext4 image}"
SIZE_MB="${3:?size in MiB}"
DEBS_DIR="${4:-}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ "$(id -u)" -ne 0 ] || [ -n "$DEBS_DIR" ]; then
    [ -n "$DEBS_DIR" ] || { echo "unprivileged build requires debs-dir" >&2; exit 1; }
    python3 "$SCRIPT_DIR/restore-ownership.py" "$ROOTFS" "$DEBS_DIR"
fi

rm -f "$OUT"
truncate -s "${SIZE_MB}M" "$OUT"
mke2fs -q -F -t ext4 \
    -L nexus-root \
    -U 6e657875-732d-4d31-8000-000000000010 \
    -E "root_owner=0:0,lazy_itable_init=0,lazy_journal_init=0" \
    -d "$ROOTFS" "$OUT"
echo "created $OUT (${SIZE_MB} MiB)"
