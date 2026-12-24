#!/usr/bin/env bash
# Build the Nexus Base (M1) Debian root filesystem into build/rootfs.
# Usage: scripts/build-rootfs.sh
# Uses config/base/packages.lock (exact package versions) when present;
# otherwise bootstraps from config/base/packages.list.
# Requires: mmdebstrap, python3, an archive keyring, and either root,
# newuidmap/newgidmap (unprivileged unshare mode), or a C compiler with
# unprivileged user namespaces (constrained sandbox path).
# shellcheck shell=bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

REPO="$(repo_root)"
cd "$REPO"

ROOTFS="${ROOTFS:-build/rootfs}"
WORK_DIR="${WORK_DIR:-build}"
SUITE="${SUITE:-trixie}"
ARCH="${ARCH:-amd64}"
DEBIAN_MIRROR="${DEBIAN_MIRROR:-https://snapshot.debian.org/archive/debian/20261224T083628Z}"
MMDEBSTRAP_BIN="${MMDEBSTRAP_BIN:-mmdebstrap}"
KEYRING_FILE="${KEYRING_FILE:-}"
SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || date +%s)}"
case "$SOURCE_DATE_EPOCH" in
    ''|*[!0-9]*) die "SOURCE_DATE_EPOCH must be an integer Unix time: $SOURCE_DATE_EPOCH" ;;
esac
export SOURCE_DATE_EPOCH
PACKAGE_LIST="$REPO/config/base/packages.list"
PACKAGES_LOCK="${PACKAGES_LOCK:-$REPO/config/base/packages.lock}"

need_cmd python3
need_cmd "$MMDEBSTRAP_BIN"

if [ -s "$PACKAGES_LOCK" ]; then
    # Every top-level package must be pinned in the lock file.
    for pkg in $(read_packages "$PACKAGE_LIST" | tr ',' ' '); do
        if ! sed -e 's/#.*//' -e 's/[[:space:]]//g' "$PACKAGES_LOCK" \
            | awk 'NF' | grep -q "^${pkg}="; then
            die "package lock is missing top-level package: $pkg"
        fi
    done
    PACKAGES="$(read_packages "$PACKAGES_LOCK")"
    PACKAGE_SOURCE="$PACKAGES_LOCK"
else
    PACKAGES="$(read_packages "$PACKAGE_LIST")"
    PACKAGE_SOURCE="$PACKAGE_LIST (unpinned bootstrap)"
fi
[ -n "$PACKAGES" ] || die "package list is empty"
mkdir -p "$WORK_DIR"
rm -rf "$ROOTFS"

MM_ARGS=(
    --arch="$ARCH"
    --variant=minbase
    --include="$PACKAGES"
)
if [ -n "$KEYRING_FILE" ]; then
    [ -s "$KEYRING_FILE" ] || die "keyring not found: $KEYRING_FILE"
    MM_ARGS+=(--keyring="$KEYRING_FILE")
fi
MM_ARGS+=("$SUITE" "$ROOTFS" "$DEBIAN_MIRROR")

log "building $SUITE/$ARCH rootfs from $PACKAGE_SOURCE"
log "mirror: $DEBIAN_MIRROR"
log "source date epoch: $SOURCE_DATE_EPOCH"

run_normal() {
    "$MMDEBSTRAP_BIN" --mode=root "${MM_ARGS[@]}"
}

run_userns() {
    unshare -Ur "$MMDEBSTRAP_BIN" --mode=root "${MM_ARGS[@]}"
}

# Unprivileged single-ID namespace: chown to unmapped groups fails. Use local
# build-only wrappers and restore package ownership when making the ext4 image.
run_sandbox_compat() {
    need_cmd gcc
    need_cmd unshare
    need_cmd dpkg-deb
    mkdir -p "$WORK_DIR"
    local tools
    tools="$(cd "$WORK_DIR" && pwd)/sandbox-tools"
    local lib="$tools/libfakechown.so"
    # This exact absolute path must resolve both on the host (for apt-get) and
    # inside the chroot (for dpkg); the setup hook copies it into the rootfs.
    local preload="/tmp/nexus-m1-libfakechown-$$.so"
    rm -rf "$tools"
    rm -f "$preload"
    mkdir -p "$tools/bin"
    gcc -shared -fPIC -O2 -o "$preload" "$SCRIPT_DIR/sandbox/fakechown.c" -ldl
    cp "$preload" "$lib"
    cat > "$tools/bin/tar" <<'EOF'
#!/bin/sh
exec /usr/bin/tar --no-same-owner "$@"
EOF
    cat > "$tools/bin/chroot" <<'EOF'
#!/bin/sh
root="$1"; shift
exec /usr/sbin/chroot "$root" /usr/bin/env LD_PRELOAD=/usr/lib/libfakechown.so "$@"
EOF
    chmod +x "$tools/bin/tar" "$tools/bin/chroot"
    local hook="mkdir -p \"\$1/usr/local/bin\" \"\$1/usr/lib\" \"\$1/tmp\"; cp \"$SCRIPT_DIR/sandbox/chown-shim.sh\" \"\$1/usr/local/bin/chown\"; chmod +x \"\$1/usr/local/bin/chown\"; cp \"$lib\" \"\$1/usr/lib/libfakechown.so\"; cp \"$preload\" \"\$1$preload\""
    local rc=0
    env LD_PRELOAD="$preload" PATH="$tools/bin:$PATH" unshare -Ur \
        "$MMDEBSTRAP_BIN" --mode=root \
        --skip=chroot/mount/dev,chroot/mount/proc,chroot/mount/sys \
        --dpkgopt=force-not-root \
        --setup-hook="$hook" \
        "${MM_ARGS[@]}" || rc=$?
    rm -f "$preload"
    return "$rc"
}

if [ "$(id -u)" -eq 0 ]; then
    run_normal
elif command -v newuidmap >/dev/null 2>&1 \
     && command -v newgidmap >/dev/null 2>&1 \
     && unshare -Ur true 2>/dev/null; then
    run_userns
else
    log "root and newuidmap unavailable: using constrained sandbox build path"
    run_sandbox_compat
fi

# Verify the essential build outputs exist before handing off to the imager.
[ -f "$ROOTFS/etc/debian_version" ] || die "rootfs build did not produce /etc/debian_version"
[ -d "$ROOTFS/lib/modules" ] || die "rootfs has no /lib/modules (kernel package missing)"
ls "$ROOTFS"/boot/vmlinuz-* >/dev/null 2>&1 || die "no kernel in $ROOTFS/boot"
ls "$ROOTFS"/boot/initrd.img-* >/dev/null 2>&1 || die "no initrd in $ROOTFS/boot"

log "rootfs ready at $ROOTFS ($(du -sh "$ROOTFS" | cut -f1))"
log "next: scripts/build-image.sh (release) or scripts/m1-gate.sh"
