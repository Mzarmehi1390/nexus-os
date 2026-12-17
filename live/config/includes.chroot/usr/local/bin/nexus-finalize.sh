#!/bin/bash
# Nexus OS encrypted-root finalizer, run inside the installed root chroot.
#
# Arguments: the ext4 root filesystem UUID found inside the LUKS2 container and
# the LUKS2 container UUID from the partition. The installer has already
# copied its unlock key file to /etc/nexus-luks.key in this root.
set -Eeuo pipefail

ROOT_UUID="$1"
CRYPT_UUID="$2"
KEYFILE=/etc/nexus-luks.key

cat > /etc/crypttab <<EOF
# /etc/crypttab - written by the Nexus OS base installer
nexus-root  UUID=$CRYPT_UUID  $KEYFILE  luks,discard
EOF
chmod 0400 "$KEYFILE"
mkdir -p /etc/cryptsetup-initramfs
cat > /etc/cryptsetup-initramfs/conf-hook <<EOF
KEYFILE_PATTERN="$KEYFILE"
EOF
update-initramfs -u -k all
