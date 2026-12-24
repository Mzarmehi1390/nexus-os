#!/usr/bin/env bash
# Apply the Nexus Base (M1) configuration to a Debian root filesystem.
# Usage: scripts/configure-rootfs.sh <rootfs-dir>
# Safe to run as root or as an unprivileged user if the directory is writable
# (it edits files directly and does not need chroot for M1 configuration).
# shellcheck shell=bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

ROOTFS="${1:-}"
[ -n "$ROOTFS" ] || die "usage: $0 <rootfs-dir>"
[ -d "$ROOTFS/etc" ] || die "not a rootfs directory: $ROOTFS"
ROOTFS="$(cd "$ROOTFS" && pwd)"
REPO="$(repo_root)"

log "configuring rootfs at $ROOTFS"

# Remove sandbox-build-only workarounds if they are present.
rm -f "$ROOTFS/usr/local/bin/chown" \
      "$ROOTFS/usr/lib/libfakechown.so" \
      "$ROOTFS/tmp/libfakechown.so"

install -d "$ROOTFS/etc/systemd/network" \
           "$ROOTFS/usr/local/sbin" \
           "$ROOTFS/etc/systemd/system/multi-user.target.wants"

# Identity.
printf 'nexus-m1\n' > "$ROOTFS/etc/hostname"
cat > "$ROOTFS/etc/hosts" <<'EOF'
127.0.0.1	localhost
127.0.1.1	nexus-m1

# The following lines are desirable for IPv6 capable hosts
::1     localhost ip6-localhost ip6-loopback
ff02::1 ip6-allnodes
ff02::2 ip6-allrouters
EOF

# Machine ID: empty file, generated on first boot.
: > "$ROOTFS/etc/machine-id"

# Networking: systemd-networkd with DHCP on the first wired interface.
install -m 0644 "$REPO/config/base/networkd/20-wired.network" \
    "$ROOTFS/etc/systemd/network/20-wired.network"

# The probe helper runs at boot and records evidence on the serial console.
install -m 0755 "$REPO/config/base/probe/nexus-m1-probe.sh" \
    "$ROOTFS/usr/local/sbin/nexus-m1-probe.sh"
install -m 0644 "$REPO/config/base/systemd/nexus-m1-probe.service" \
    "$ROOTFS/etc/systemd/system/nexus-m1-probe.service"
install -m 0644 "$REPO/config/base/systemd/nexus-m1-probe.timer" \
    "$ROOTFS/etc/systemd/system/nexus-m1-probe.timer"

# Enable base services explicitly (presets are not guaranteed in a chroot build).
link_unit() {
    local unit="$1" wants_dir="$ROOTFS/etc/systemd/system/multi-user.target.wants"
    local target="$ROOTFS/lib/systemd/system/$unit"
    [ -e "$target" ] || die "unit not found in rootfs: $unit"
    ln -sfn "/lib/systemd/system/$unit" "$wants_dir/$unit"
}
install -d "$ROOTFS/etc/systemd/system/multi-user.target.wants"
link_unit systemd-networkd.service
link_unit systemd-resolved.service
link_unit systemd-timesyncd.service
# The probe is triggered by a timer so it does not extend the boot transaction
# (a service wanted by multi-user.target would delay boot-complete state).
rm -f "$ROOTFS/etc/systemd/system/multi-user.target.wants/nexus-m1-probe.service"
install -d "$ROOTFS/etc/systemd/system/timers.target.wants"
ln -sfn /etc/systemd/system/nexus-m1-probe.timer \
    "$ROOTFS/etc/systemd/system/timers.target.wants/nexus-m1-probe.timer"

# Timezone.
ln -sfn /usr/share/zoneinfo/UTC "$ROOTFS/etc/localtime"

# Root console login for the M1 test image.
# This password is for the M1 test image only and must not ship in release
# images. Override with NEXUS_ROOT_PASSWORD or set it empty to lock root.
ROOT_PASSWORD="${NEXUS_ROOT_PASSWORD-nexus}"
python3 - "$ROOTFS" "$ROOT_PASSWORD" <<'PY'
import sys, subprocess, pathlib, re
rootfs, password = sys.argv[1], sys.argv[2]
shadow_path = pathlib.Path(rootfs) / "etc/shadow"
shadow = shadow_path.read_text()
if password == "":
    new_hash = "*"
else:
    new_hash = subprocess.check_output(
        ["openssl", "passwd", "-6", "-salt", "nexusm1", password], text=True
    ).strip()
lines = shadow.splitlines()
out = []
found = False
for line in lines:
    fields = line.split(":")
    if fields and fields[0] == "root":
        fields[1] = new_hash
        line = ":".join(fields)
        found = True
    out.append(line)
if not found:
    raise SystemExit("root entry not found in /etc/shadow")
shadow_path.write_text("\n".join(out) + "\n")
PY
chmod 0640 "$ROOTFS/etc/shadow"

# Keep APT sources pointed at the same pinned repository used by the build.
if [ -n "${DEBIAN_MIRROR:-}" ]; then
    mkdir -p "$ROOTFS/etc/apt/sources.list.d"
    printf 'deb %s trixie main\n' "${DEBIAN_MIRROR%/}" > "$ROOTFS/etc/apt/sources.list"
    rm -f "$ROOTFS"/etc/apt/sources.list.d/*.sources
fi

# Trim build-only data.
rm -rf "$ROOTFS/var/cache/apt/archives/"*.deb "$ROOTFS/var/lib/apt/lists/"* 2>/dev/null || true

log "rootfs configuration complete"
