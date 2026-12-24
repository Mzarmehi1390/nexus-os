#!/usr/bin/env bash
# Apply the Nexus Base (M1) configuration to a Debian root filesystem.
# Usage: NEXUS_IMAGE_PROFILE=release|test scripts/configure-rootfs.sh <rootfs-dir>
#
# Profiles:
#   release (default): root account locked, serial and local gettys masked,
#                      no probe service, network update timers masked.
#   test:              probe service/timer installed, serial getty enabled,
#                      root password set from NEXUS_TEST_ROOT_PASSWORD (required,
#                      minimum 12 characters). This is a test configuration only;
#                      never ship a test image.
#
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

PROFILE="${NEXUS_IMAGE_PROFILE:-release}"
case "$PROFILE" in
    release|test) ;;
    *) die "invalid NEXUS_IMAGE_PROFILE: $PROFILE (expected release or test)" ;;
esac

TEST_PASSWORD="${NEXUS_TEST_ROOT_PASSWORD-}"
if [ "$PROFILE" = "test" ]; then
    [ -n "$TEST_PASSWORD" ] || die "NEXUS_IMAGE_PROFILE=test requires NEXUS_TEST_ROOT_PASSWORD (no default password exists)"
    if [ "${#TEST_PASSWORD}" -lt 12 ]; then
        die "NEXUS_TEST_ROOT_PASSWORD must be at least 12 characters"
    fi
else
    if [ -n "$TEST_PASSWORD" ]; then
        die "NEXUS_TEST_ROOT_PASSWORD is set but NEXUS_IMAGE_PROFILE=release; refusing to put test credentials in a release image"
    fi
fi

log "configuring rootfs at $ROOTFS (profile: $PROFILE)"

# Remove sandbox-build-only workarounds if they are present.
rm -f "$ROOTFS/usr/local/bin/chown" \
      "$ROOTFS/usr/lib/libfakechown.so" \
      "$ROOTFS/tmp/libfakechown.so" \
      "$ROOTFS"/tmp/nexus-m1-libfakechown-*.so

install -d "$ROOTFS/etc/systemd/network" \
           "$ROOTFS/usr/local/sbin" \
           "$ROOTFS/etc/systemd/system/multi-user.target.wants" \
           "$ROOTFS/etc/systemd/system/timers.target.wants"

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
chmod 0644 "$ROOTFS/etc/machine-id"

# Networking: systemd-networkd with DHCP on the first wired interface.
install -m 0644 "$REPO/config/base/networkd/20-wired.network" \
    "$ROOTFS/etc/systemd/network/20-wired.network"

# Reset profile-specific and probe artifacts so profile switches are idempotent.
rm -f "$ROOTFS/usr/local/sbin/nexus-m1-probe.sh" \
      "$ROOTFS/etc/systemd/system/nexus-m1-probe.service" \
      "$ROOTFS/etc/systemd/system/nexus-m1-probe.timer" \
      "$ROOTFS/etc/systemd/system/multi-user.target.wants/nexus-m1-probe.service" \
      "$ROOTFS/etc/systemd/system/timers.target.wants/nexus-m1-probe.timer" \
      "$ROOTFS/etc/systemd/system/serial-getty@ttyS0.service" \
      "$ROOTFS/etc/systemd/system/getty@tty1.service"

# Enable base services explicitly (presets are not guaranteed in a chroot build).
link_unit() {
    local unit="$1" wants_dir="$ROOTFS/etc/systemd/system/multi-user.target.wants"
    local target="$ROOTFS/lib/systemd/system/$unit"
    [ -e "$target" ] || die "unit not found in rootfs: $unit"
    ln -sfn "/lib/systemd/system/$unit" "$wants_dir/$unit"
}
link_unit systemd-networkd.service
link_unit systemd-resolved.service
link_unit systemd-timesyncd.service

# Keep the default image quiet and conservative: no automatic APT list/download
# timers. Updates are explicit until the M5 update design exists.
for unit in apt-daily.timer apt-daily-upgrade.timer; do
    if [ -e "$ROOTFS/lib/systemd/system/$unit" ]; then
        ln -sfn /dev/null "$ROOTFS/etc/systemd/system/$unit"
        rm -f "$ROOTFS/etc/systemd/system/timers.target.wants/$unit"
    fi
done

if [ "$PROFILE" = "test" ]; then
    # Test-only boot probe. It records evidence on the serial console and in
    # /run; it is not installed in release images.
    install -m 0755 "$REPO/config/base/probe/nexus-m1-probe.sh" \
        "$ROOTFS/usr/local/sbin/nexus-m1-probe.sh"
    install -m 0644 "$REPO/config/base/systemd/nexus-m1-probe.service" \
        "$ROOTFS/etc/systemd/system/nexus-m1-probe.service"
    install -m 0644 "$REPO/config/base/systemd/nexus-m1-probe.timer" \
        "$ROOTFS/etc/systemd/system/nexus-m1-probe.timer"
    # The probe is triggered by a timer so it does not extend the boot
    # transaction.
    ln -sfn /etc/systemd/system/nexus-m1-probe.timer \
        "$ROOTFS/etc/systemd/system/timers.target.wants/nexus-m1-probe.timer"
else
    # Release posture: no getty login on serial or local console. Root is
    # locked below, so getty prompts would not authenticate anyway; masking
    # removes the prompts and the login service.
    ln -sfn /dev/null "$ROOTFS/etc/systemd/system/serial-getty@ttyS0.service"
    ln -sfn /dev/null "$ROOTFS/etc/systemd/system/getty@tty1.service"
fi

# Timezone.
ln -sfn /usr/share/zoneinfo/UTC "$ROOTFS/etc/localtime"

# Root account and password policy.
# Release: root is locked ("*"). Test: hash the explicit test password with a
# random salt. There is no default credential in this repository.
python3 - "$ROOTFS" "$PROFILE" "$TEST_PASSWORD" <<'PY'
import pathlib
import secrets
import subprocess
import sys

rootfs = pathlib.Path(sys.argv[1])
profile = sys.argv[2]
test_password = sys.argv[3]

shadow_path = rootfs / "etc/shadow"
shadow = shadow_path.read_text()

if profile == "test":
    salt = secrets.token_hex(8)
    result = subprocess.run(
        ["openssl", "passwd", "-6", "-salt", salt, "-stdin"],
        input=test_password + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    root_hash = result.stdout.strip()
    if not root_hash.startswith("$6$"):
        raise SystemExit("failed to generate SHA-512 password hash")
else:
    root_hash = "*"

lines = shadow.splitlines()
out = []
found_root = False
for line in lines:
    fields = line.split(":")
    if not fields or not fields[0]:
        continue
    if len(fields) < 2:
        raise SystemExit(f"malformed /etc/shadow entry: {fields[0]}")
    if fields[0] == "root":
        fields[1] = root_hash
        found_root = True
    elif not (fields[1].startswith("*") or fields[1].startswith("!")):
        raise SystemExit(f"unexpected password hash for non-root account: {fields[0]}")
    out.append(":".join(fields))

if not found_root:
    raise SystemExit("root entry not found in /etc/shadow")

shadow_path.write_text("\n".join(out) + "\n")
print(f"root account configured for profile {profile}")
PY

chmod 0640 "$ROOTFS/etc/shadow" "$ROOTFS/etc/gshadow"
chmod 0644 "$ROOTFS/etc/passwd" "$ROOTFS/etc/group"
[ -d "$ROOTFS/root" ] && chmod 0700 "$ROOTFS/root"
chmod 1777 "$ROOTFS/tmp"

# Keep APT sources pointed at the same pinned repository used by the build.
if [ -n "${DEBIAN_MIRROR:-}" ]; then
    mkdir -p "$ROOTFS/etc/apt/sources.list.d"
    printf 'deb %s trixie main\n' "${DEBIAN_MIRROR%/}" > "$ROOTFS/etc/apt/sources.list"
    rm -f "$ROOTFS"/etc/apt/sources.list.d/*.sources
fi

# Trim build-only data.
rm -rf "$ROOTFS/var/cache/apt/archives/"*.deb "$ROOTFS/var/lib/apt/lists/"* 2>/dev/null || true

if [ "$PROFILE" = "test" ]; then
    log "WARNING: test profile image contains an ephemeral root credential and probe; do not ship it"
else
    log "release profile: root locked, serial/local getty masked, probe absent"
fi
log "rootfs configuration complete"
