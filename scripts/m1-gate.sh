#!/usr/bin/env bash
# M1 release gate: build the release image, run release checks and boot it,
# then build a test-profile image with an ephemeral credential and run the
# interactive smoke test (probe, serial login, rescue.target).
#
# Usage: scripts/m1-gate.sh
# Requires: build/rootfs already built by scripts/build-rootfs.sh.
# Environment (optional): OUT_DIR (release out dir, default out),
#   TEST_OUT_DIR (default out/test), FAKEROOT_BIN, DEBS_DIR, QEMU_BIN,
#   OVMF_CODE, OVMF_VARS, QEMU_DATA_DIR, etc.
# shellcheck shell=bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

REPO="$(repo_root)"
cd "$REPO"

OUT_DIR="${OUT_DIR:-out}"
TEST_OUT_DIR="${TEST_OUT_DIR:-out/test}"
mkdir -p build/test-logs

log "M1 gate stage 1/4: build release image (root locked, no test credential)"
env -u NEXUS_TEST_ROOT_PASSWORD NEXUS_IMAGE_PROFILE=release \
    OUT_DIR="$OUT_DIR" ./scripts/build-image.sh

log "M1 gate stage 2/4: check release rootfs, ESP config, package lock and metadata"
python3 tests/security/check_release_rootfs.py \
    build/rootfs build/esp-tree "$OUT_DIR/m1-build-info.txt"
python3 tests/security/check_package_lock.py \
    "$OUT_DIR/package-manifest.txt" config/base/packages.lock

# Negative tests: the release profile must refuse test credentials, and the
# test profile must require a non-default password of at least 12 characters.
# These checks fail before configure-rootfs.sh changes any file.
if env NEXUS_IMAGE_PROFILE=release NEXUS_TEST_ROOT_PASSWORD=not-a-release-secret \
    ./scripts/configure-rootfs.sh build/rootfs >/dev/null 2>&1; then
    die "credential policy failed: release profile accepted NEXUS_TEST_ROOT_PASSWORD"
fi
if env -u NEXUS_TEST_ROOT_PASSWORD NEXUS_IMAGE_PROFILE=test \
    ./scripts/configure-rootfs.sh build/rootfs >/dev/null 2>&1; then
    die "credential policy failed: test profile accepted an empty password"
fi
if env NEXUS_IMAGE_PROFILE=test NEXUS_TEST_ROOT_PASSWORD=short \
    ./scripts/configure-rootfs.sh build/rootfs >/dev/null 2>&1; then
    die "credential policy failed: test profile accepted a short password"
fi
log "credential policy checks PASS (release refuses test password; test requires strong password)"

log "M1 gate stage 3/4: boot release image in QEMU/OVMF"
python3 -u tests/smoke/release_boot_test.py \
    --image "$OUT_DIR/nexus-m1-amd64.img" \
    --log build/test-logs/m1-release-boot-serial.log

log "M1 gate stage 4/4: build test image with ephemeral credential and run interactive smoke test"
need_cmd openssl
rm -rf "$TEST_OUT_DIR"
mkdir -p "$TEST_OUT_DIR"
TEST_PASSWORD="$(openssl rand -hex 16)"
cleanup() { unset TEST_PASSWORD; }
trap cleanup EXIT
NEXUS_IMAGE_PROFILE=test NEXUS_TEST_ROOT_PASSWORD="$TEST_PASSWORD" \
    OUT_DIR="$TEST_OUT_DIR" ./scripts/build-image.sh
NEXUS_TEST_ROOT_PASSWORD="$TEST_PASSWORD" \
    python3 -u tests/smoke/qemu_boot_test.py \
        --image "$TEST_OUT_DIR/nexus-m1-amd64.img" \
        --log build/test-logs/m1-boot-serial.log

RELEASE_HASH="$(awk '{print $1}' "$OUT_DIR/SHA256SUMS")"
log "M1 GATE PASS: release checks, release boot and test-profile smoke tests passed"
log "release image: $OUT_DIR/nexus-m1-amd64.img (sha256 $RELEASE_HASH)"
