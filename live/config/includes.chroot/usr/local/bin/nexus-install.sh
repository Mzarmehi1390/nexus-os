#!/bin/bash
# Nexus OS base installer: install the running live system to a blank disk.
#
# Started by the sddm.service drop-in (etc/systemd/system/sddm.service.d/
# nexus-install.conf) with its output on /dev/console, which the live kernel
# command line maps to the serial console in CI. It is inert unless one blank
# virtio disk is attached as /dev/vda, which is how the install gate provides a
# target; an ordinary live boot has no such disk and this script exits at once.
#
# Partitioning, formatting, unpacking and bootloader installation use the
# mature Debian tools already in the image (sfdisk, mkfs.vfat, mkfs.ext4,
# unsquashfs, grub-install). This is the base install path only: one ext4 root
# and a UEFI ESP, no encryption. Encryption, snapshots, rollback and
# interactive user setup are later, separately tested gates.

set -Eeuo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

DISK=/dev/vda
TARGET=/target

log() { echo "nexus-install: $*"; }
die() { echo "nexus-install: FATAL: $*" >&2; exit 1; }

shutdown_after_failure() {
  local rc=$?
  echo "nexus-install: FAILED at line ${LINENO} with exit code ${rc}" >&2
  sync || true
  systemctl poweroff --no-block || true
}
trap shutdown_after_failure ERR

log "installer starting"

[ -b "$DISK" ] || { log "no $DISK attached, nothing to install"; trap - ERR; exit 0; }
if [ -e "${DISK}1" ] || [ -e "${DISK}2" ]; then
  log "$DISK is already partitioned, nothing to install"
  trap - ERR
  exit 0
fi

MEDIUM=""
for candidate in /run/live/medium /lib/live/mount/medium; do
  if [ -f "$candidate/live/filesystem.squashfs" ]; then
    MEDIUM="$candidate"
    break
  fi
done
[ -n "$MEDIUM" ] || die "live medium with live/filesystem.squashfs not found"
log "live medium: $MEDIUM"

for tool in sfdisk mkfs.vfat mkfs.ext4 unsquashfs blkid mount chroot cryptsetup; do
  command -v "$tool" >/dev/null || die "required tool is missing from the live image: $tool"
done

log "partitioning $DISK: 512 MiB UEFI ESP + ext4 root"
sfdisk --wipe always --wipe-partitions always "$DISK" >/dev/null <<'EOF'
label: gpt
start=2048, size=1048576, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, name="NEXUS-ESP"
type=0FC63DAF-8483-4772-8E79-3D69D8477DE4, name="NEXUS-ROOT"
EOF

for attempt in $(seq 1 30); do
  [ -b "${DISK}1" ] && [ -b "${DISK}2" ] && break
  partx -u "$DISK" 2>/dev/null || blockdev --rereadpt "$DISK" 2>/dev/null || true
  sleep 1
done
[ -b "${DISK}1" ] && [ -b "${DISK}2" ] || die "partition device nodes ${DISK}1/${DISK}2 did not appear"

log "formatting the ESP and the encrypted root filesystem"
mkfs.vfat -F 32 -n NEXUS-ESP "${DISK}1" >/dev/null
head -c 64 /dev/urandom > /tmp/nexus-luks.key
chmod 400 /tmp/nexus-luks.key
# pbkdf2 with few iterations is a test-machine choice: argon2 defaults would
# spend minutes of TCG boot time. A real key policy is a later gate.
cryptsetup luksFormat --type luks2 --cipher aes-xts-plain64 --key-size 512 \
  --pbkdf pbkdf2 --pbkdf-force-iterations 1000 \
  --batch-mode --key-file /tmp/nexus-luks.key "${DISK}2"
printf 'nexus\n' | cryptsetup luksAddKey --batch-mode \
  --key-file /tmp/nexus-luks.key "${DISK}2"
cryptsetup luksOpen --key-file /tmp/nexus-luks.key "${DISK}2" nexus-root
mkfs.ext4 -F -L NEXUS-ROOT /dev/mapper/nexus-root >/dev/null

mkdir -p "$TARGET"
mount /dev/mapper/nexus-root "$TARGET"
mkdir -p "$TARGET/boot/efi"
mount "${DISK}1" "$TARGET/boot/efi"

log "unpacking the live root filesystem onto the disk (slowest step under emulation)"
unsquashfs -f -d "$TARGET" "$MEDIUM/live/filesystem.squashfs" >/dev/null 2>&1 || die "unsquashfs failed"
sync
log "root filesystem unpacked"

ROOT_UUID="$(blkid -s UUID -o value /dev/mapper/nexus-root)"
CRYPT_UUID="$(blkid -s UUID -o value "${DISK}2")"
ESP_UUID="$(blkid -s UUID -o value "${DISK}1")"
[ -n "$ROOT_UUID" ] && [ -n "$CRYPT_UUID" ] && [ -n "$ESP_UUID" ] || die "could not read the filesystem UUIDs"

cat > "$TARGET/etc/fstab" <<EOF
# /etc/fstab — written by the Nexus OS base installer
UUID=$ROOT_UUID  /          ext4  errors=remount-ro  0  1
UUID=$ESP_UUID   /boot/efi  vfat  umask=0077         0  1
EOF

cat > "$TARGET/etc/crypttab" <<EOF
# /etc/crypttab - written by the Nexus OS base installer
nexus-root  UUID=$CRYPT_UUID  /etc/nexus-luks.key  luks,discard
EOF
install -m 0400 -o root -g root /tmp/nexus-luks.key "$TARGET/etc/nexus-luks.key"
mkdir -p "$TARGET/etc/cryptsetup-initramfs"
cat > "$TARGET/etc/cryptsetup-initramfs/conf-hook" <<EOF
KEYFILE_PATTERN="/etc/nexus-luks.key"
EOF

echo "nexus" > "$TARGET/etc/hostname"
cat > "$TARGET/etc/hosts" <<'EOF'
127.0.0.1 localhost
127.0.1.1 nexus
::1       localhost ip6-localhost ip6-loopback
EOF

for fs in dev dev/pts proc sys run; do
  mkdir -p "$TARGET/$fs"
  mount --bind "/$fs" "$TARGET/$fs"
done

chroot "$TARGET" systemd-machine-id-setup

if ! chroot "$TARGET" id nexus >/dev/null 2>&1; then
  chroot "$TARGET" useradd -m -s /bin/bash -G sudo,adm,audio,video,plugdev,netdev,dialout,cdrom nexus
fi
# Placeholder credential until the installer collects the user's own password:
# the live image already signs this account in automatically, and SDDM needs a
# usable password for the PAM stack.
echo 'nexus:nexus' | chroot "$TARGET" chpasswd

mkdir -p "$TARGET/etc/default/grub.d"
cat > "$TARGET/etc/default/grub.d/99-nexus-serial.cfg" <<'EOF'
# The installed base keeps the serial console on the kernel command line so
# automated boot evidence can read the kernel and journal without a
# framebuffer. No quiet: the kernel version line is the first boot milestone.
GRUB_CMDLINE_LINUX_DEFAULT=""
GRUB_CMDLINE_LINUX="console=tty0 console=ttyS0,115200n8"
EOF

log "finalizing the encrypted root in the installed system"
chroot "$TARGET" bash /usr/local/bin/nexus-finalize.sh "$ROOT_UUID" "$CRYPT_UUID"
log "installing GRUB for UEFI into the ESP and generating grub.cfg"
chroot "$TARGET" grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=nexus --removable --no-nvram
chroot "$TARGET" update-grub

sync
for fs in run sys proc dev/pts dev; do umount "$TARGET/$fs" || true; done
umount "$TARGET/boot/efi"
umount "$TARGET"
sync

log "install complete: $DISK holds an installed Nexus OS"
trap - ERR
systemctl poweroff --no-block || true
exit 0
