#!/usr/bin/env bash
# Boot the Nexus M1 image in QEMU/OVMF.
# Usage: scripts/run-qemu.sh [image] [extra qemu args...]
# Environment:
#   QEMU_BIN         qemu-system-x86_64 binary (default: qemu-system-x86_64)
#   OVMF_CODE        OVMF code firmware (default: /usr/share/OVMF/OVMF_CODE_4M.fd)
#   OVMF_VARS        OVMF vars template  (default: /usr/share/OVMF/OVMF_VARS_4M.fd)
#   MEM_MB           guest memory in MiB (default: 512)
#   SMP              vCPUs (default: 2)
#   SERIAL           serial backend (default: stdio)
#   DISPLAY_MODE     QEMU display option (default: none)
# shellcheck shell=bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/lib/common.sh
source "$SCRIPT_DIR/lib/common.sh"

REPO="$(repo_root)"
IMAGE="${1:-$REPO/out/nexus-m1-amd64.img}"
[ "$#" -gt 0 ] && shift || true

QEMU_BIN="${QEMU_BIN:-qemu-system-x86_64}"
QEMU_DATA_DIR="${QEMU_DATA_DIR:-/usr/share/qemu}"
OVMF_CODE="${OVMF_CODE:-/usr/share/OVMF/OVMF_CODE_4M.fd}"
OVMF_VARS="${OVMF_VARS:-/usr/share/OVMF/OVMF_VARS_4M.fd}"
MEM_MB="${MEM_MB:-512}"
SMP="${SMP:-2}"
SERIAL="${SERIAL:-stdio}"
DISPLAY_MODE="${DISPLAY_MODE:-none}"
OVMF_VARS_COPY="${OVMF_VARS_COPY:-$REPO/build/ovmf_vars.fd}"

need_cmd "$QEMU_BIN"
[ -s "$IMAGE" ] || die "image not found: $IMAGE"
[ -s "$OVMF_CODE" ] || die "OVMF code firmware not found: $OVMF_CODE"
[ -s "$OVMF_VARS" ] || die "OVMF vars template not found: $OVMF_VARS"

mkdir -p "$(dirname "$OVMF_VARS_COPY")"
cp -f "$OVMF_VARS" "$OVMF_VARS_COPY"
chmod u+w "$OVMF_VARS_COPY"

exec "$QEMU_BIN" \
    -machine q35,accel=tcg \
    -L "$QEMU_DATA_DIR" \
    -cpu max \
    -m "$MEM_MB" \
    -smp "$SMP" \
    -display "$DISPLAY_MODE" \
    -serial "$SERIAL" \
    -monitor none \
    -no-reboot \
    -drive "if=pflash,format=raw,readonly=on,file=$OVMF_CODE" \
    -drive "if=pflash,format=raw,file=$OVMF_VARS_COPY" \
    -drive "if=virtio,format=raw,file=$IMAGE" \
    -netdev user,id=net0 \
    -device virtio-net-pci,netdev=net0 \
    -device virtio-keyboard-pci \
    -device virtio-tablet-pci \
    -device virtio-rng-pci \
    -boot order=c \
    "$@"
