#!/usr/bin/env bash
# Build the bootable Nexus M1 UEFI disk image.
# Usage:
#   scripts/build-image.sh                       # release profile (default)
#   NEXUS_IMAGE_PROFILE=test NEXUS_TEST_ROOT_PASSWORD=<secret> scripts/build-image.sh
# Inputs:  build/rootfs (from scripts/build-rootfs.sh)
# Outputs: out/nexus-m1-amd64.img, out/package-manifest.txt, out/SHA256SUMS,
#          out/m1-build-info.txt, out/image-layout.txt
# shellcheck shell=bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

REPO="$(repo_root)"
cd "$REPO"

ROOTFS="${ROOTFS:-build/rootfs}"
OUT_DIR="${OUT_DIR:-out}"
BUILD_DIR="${BUILD_DIR:-build}"
ESP_MIB="${ESP_MIB:-128}"
ROOT_MIB="${ROOT_MIB:-768}"
DEBS_DIR="${DEBS_DIR:-}"
FAKEROOT_BIN="${FAKEROOT_BIN:-fakeroot}"
ROOT_PARTUUID="6e657875-732d-4d31-8000-000000000002"
DEBIAN_MIRROR="${DEBIAN_MIRROR:-https://snapshot.debian.org/archive/debian/20261224T083628Z}"
PROFILE="${NEXUS_IMAGE_PROFILE:-release}"

case "$PROFILE" in
    release|test) ;;
    *) die "invalid NEXUS_IMAGE_PROFILE: $PROFILE (expected release or test)" ;;
esac
if [ "$PROFILE" = "test" ]; then
    [ -n "${NEXUS_TEST_ROOT_PASSWORD-}" ] || die "test profile requires NEXUS_TEST_ROOT_PASSWORD (no default exists)"
else
    [ -z "${NEXUS_TEST_ROOT_PASSWORD-}" ] || die "NEXUS_TEST_ROOT_PASSWORD is set but profile is release; refusing to build a release image with a test credential"
fi

SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || date +%s)}"
case "$SOURCE_DATE_EPOCH" in
    ''|*[!0-9]*) die "SOURCE_DATE_EPOCH must be an integer Unix time: $SOURCE_DATE_EPOCH" ;;
esac
export SOURCE_DATE_EPOCH

need_cmd python3
need_cmd mkfs.vfat
need_cmd mcopy
need_cmd mmd
need_cmd mke2fs
need_cmd sha256sum
need_cmd dpkg-deb
need_cmd dpkg-query

[ -d "$ROOTFS" ] || die "rootfs not found: $ROOTFS (run scripts/build-rootfs.sh first)"
mkdir -p "$OUT_DIR" "$BUILD_DIR"

log "applying Nexus Base configuration to $ROOTFS (profile: $PROFILE)"
DEBIAN_MIRROR="$DEBIAN_MIRROR" NEXUS_IMAGE_PROFILE="$PROFILE" \
    "$SCRIPT_DIR/configure-rootfs.sh" "$ROOTFS"

# Normalize mtimes so file content and timestamps are independent of build time.
find "$ROOTFS" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +

KERNEL="$(find "$ROOTFS/boot" -maxdepth 1 -name 'vmlinuz-*' | sort | head -1)"
INITRD="$(find "$ROOTFS/boot" -maxdepth 1 -name 'initrd.img-*' | sort | head -1)"
[ -n "$KERNEL" ] && [ -s "$KERNEL" ] || die "kernel image not found in $ROOTFS/boot"
[ -n "$INITRD" ] && [ -s "$INITRD" ] || die "initrd not found in $ROOTFS/boot (needs initramfs-tools)"
KERNEL_RELEASE="$(basename "$KERNEL" | sed 's/^vmlinuz-//')"
log "kernel release: $KERNEL_RELEASE"

SYSTEMD_BOOT="$ROOTFS/usr/lib/systemd/boot/efi/systemd-bootx64.efi"
[ -s "$SYSTEMD_BOOT" ] || die "systemd-boot EFI binary not found: $SYSTEMD_BOOT"

# 1. ESP image
ESP="$BUILD_DIR/esp.img"
log "creating ${ESP_MIB} MiB FAT32 ESP image"
rm -f "$ESP"
truncate -s "${ESP_MIB}M" "$ESP"
MKFS_VFAT_OPTS=(-F 32 -n NEXUSESP -i 4e585332)
if mkfs.vfat --help 2>&1 | grep -q -- '--invariant'; then
    MKFS_VFAT_OPTS+=(--invariant)
fi
mkfs.vfat "${MKFS_VFAT_OPTS[@]}" "$ESP" >/dev/null

ESP_TREE="$BUILD_DIR/esp-tree"
rm -rf "$ESP_TREE"
mkdir -p "$ESP_TREE/loader/entries"
cat > "$ESP_TREE/loader/loader.conf" <<EOF
default nexus.conf
timeout 3
editor no
console-mode max
EOF
COMMON_OPTS="root=PARTUUID=${ROOT_PARTUUID} rw console=tty0 console=ttyS0,115200 systemd.show_status=yes systemd.gpt_auto=0"
cat > "$ESP_TREE/loader/entries/nexus.conf" <<EOF
title Nexus OS M1 (Debian 13, Linux ${KERNEL_RELEASE})
linux /vmlinuz
initrd /initrd.img
options ${COMMON_OPTS}
EOF
cat > "$ESP_TREE/loader/entries/nexus-recovery.conf" <<EOF
title Nexus OS M1 recovery (rescue.target)
linux /vmlinuz
initrd /initrd.img
options ${COMMON_OPTS} systemd.unit=rescue.target
EOF
touch -d "@$SOURCE_DATE_EPOCH" "$ESP_TREE/loader/loader.conf" "$ESP_TREE"/loader/entries/*.conf

export MTOOLS_SKIP_CHECK=1
mmd -i "$ESP" ::/EFI ::/EFI/BOOT ::/EFI/systemd ::/loader ::/loader/entries
mcopy -m -i "$ESP" "$SYSTEMD_BOOT" ::/EFI/BOOT/BOOTX64.EFI
mcopy -m -i "$ESP" "$SYSTEMD_BOOT" ::/EFI/systemd/systemd-bootx64.efi
mcopy -m -i "$ESP" "$ESP_TREE/loader/loader.conf" ::/loader/loader.conf
mcopy -m -i "$ESP" "$ESP_TREE/loader/entries/nexus.conf" ::/loader/entries/nexus.conf
mcopy -m -i "$ESP" "$ESP_TREE/loader/entries/nexus-recovery.conf" ::/loader/entries/nexus-recovery.conf
mcopy -m -i "$ESP" "$KERNEL" ::/vmlinuz
mcopy -m -i "$ESP" "$INITRD" ::/initrd.img

# 2. Root ext4 image
ROOT_IMG="$BUILD_DIR/rootfs.ext4"
USED_MIB="$(du -sm "$ROOTFS" | awk '{print $1}')"
MIN_MIB=$((USED_MIB + 256))
if [ "$ROOT_MIB" -lt "$MIN_MIB" ]; then
    log "raising root size from ${ROOT_MIB} MiB to ${MIN_MIB} MiB (rootfs uses ${USED_MIB} MiB)"
    ROOT_MIB="$MIN_MIB"
fi
log "creating ${ROOT_MIB} MiB ext4 root filesystem (rootfs uses ${USED_MIB} MiB)"
if [ "$(id -u)" -eq 0 ] && [ -z "$DEBS_DIR" ]; then
    "$SCRIPT_DIR/make-rootfs-ext4.sh" "$ROOTFS" "$ROOT_IMG" "$ROOT_MIB"
else
    need_cmd "$FAKEROOT_BIN"
    [ -n "$DEBS_DIR" ] || die "unprivileged image build needs DEBS_DIR (dir with installed .deb files)"
    "$FAKEROOT_BIN" -- "$SCRIPT_DIR/make-rootfs-ext4.sh" "$ROOTFS" "$ROOT_IMG" "$ROOT_MIB" "$DEBS_DIR"
fi

# 3. Assemble GPT disk image
IMAGE="$OUT_DIR/nexus-m1-amd64.img"
log "assembling GPT disk image: $IMAGE"
python3 "$SCRIPT_DIR/make-gpt.py" "$ESP" "$ROOT_IMG" "$IMAGE" | tee "$OUT_DIR/image-layout.txt"

# 4. Manifests and metadata
{
    echo "# Nexus Base M1 installed packages"
    dpkg-query --admindir="$ROOTFS/var/lib/dpkg" -W \
        -f='${Package}\t${Version}\t${Architecture}\n' | sort
} > "$OUT_DIR/package-manifest.txt"

KERNEL_PKG_VERSION="$(awk '$1=="linux-image-'"$KERNEL_RELEASE"'" || $1 ~ /^linux-image-/ {print $1" "$2}' "$OUT_DIR/package-manifest.txt" | head -1)"
if [ "$PROFILE" = "test" ]; then
    ROOT_ACCOUNT="test-credential"
    SERIAL_GETTY="enabled"
    PROBE="enabled"
else
    ROOT_ACCOUNT="locked"
    SERIAL_GETTY="masked"
    PROBE="absent"
fi
{
    echo "image=nexus-m1-amd64.img"
    echo "image_profile=$PROFILE"
    echo "root_account=$ROOT_ACCOUNT"
    echo "serial_getty=$SERIAL_GETTY"
    echo "probe=$PROBE"
    echo "build_date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "source_date_epoch=$SOURCE_DATE_EPOCH"
    echo "source_commit=$(git rev-parse HEAD 2>/dev/null || echo unknown)"
    echo "debian_suite=trixie"
    echo "debian_version=$(cat "$ROOTFS/etc/debian_version")"
    echo "debian_mirror=$DEBIAN_MIRROR"
    echo "kernel_release=$KERNEL_RELEASE"
    echo "kernel_package=$KERNEL_PKG_VERSION"
    echo "systemd_version=$(dpkg-query --admindir="$ROOTFS/var/lib/dpkg" -W -f='${Version}' systemd)"
    echo "systemd_boot_sha256=$(sha256sum "$SYSTEMD_BOOT" | awk '{print $1}')"
    echo "rootfs_used_bytes=$(du -sb "$ROOTFS" | awk '{print $1}')"
    echo "esp_bytes=$(stat -c %s "$ESP")"
    echo "rootfs_ext4_bytes=$(stat -c %s "$ROOT_IMG")"
    echo "image_bytes=$(stat -c %s "$IMAGE")"
    echo "root_partuuid=$ROOT_PARTUUID"
    echo "kernel_sha256=$(sha256sum "$KERNEL" | awk '{print $1}')"
    echo "initrd_sha256=$(sha256sum "$INITRD" | awk '{print $1}')"
} > "$OUT_DIR/m1-build-info.txt"

( cd "$OUT_DIR" && sha256sum nexus-m1-amd64.img > SHA256SUMS )

if [ "$PROFILE" = "test" ]; then
    log "WARNING: test profile image has an ephemeral root credential and probe; do not distribute it"
fi
log "build complete: $IMAGE"
cat "$OUT_DIR/SHA256SUMS"
