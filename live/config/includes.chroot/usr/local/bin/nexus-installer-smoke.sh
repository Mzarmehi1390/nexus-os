#!/bin/bash
# Nexus OS installer readiness probe (live image only).
#
# The install test boots the live ISO with one blank virtio disk attached.
# A normal boot has no such disk, so this probe is a no-op there and the
# desktop boot test is unaffected. When the blank disk is present, the probe
# waits for the live user's Wayland session and starts Calamares on it with
# debug logging, so the serial console records whether the installer
# configuration shipped in the image is accepted by the real Calamares binary.

set -u

log() { echo "nexus-installer-smoke: $*"; }

[ -b /dev/vda ] || { log "no /dev/vda attached, nothing to probe"; exit 0; }
if [ -e /dev/vda1 ]; then
  log "/dev/vda is already partitioned, nothing to probe"
  exit 0
fi

uid="$(id -u nexus 2>/dev/null || true)"
if [ -z "$uid" ]; then
  log "the live user nexus does not exist"
  exit 1
fi

socket="/run/user/$uid/wayland-0"
waited=0
while [ ! -S "$socket" ] && [ "$waited" -lt 200 ]; do
  sleep 2
  waited=$((waited + 1))
done
if [ ! -S "$socket" ]; then
  log "no Wayland socket at $socket after $((waited * 2))s"
  exit 1
fi

log "Wayland session is up at $socket; starting Calamares for 240s of boot"
log "calamares binary: $(command -v calamares || echo MISSING)"
log "settings.conf branding: $(sed -n 's/^branding:[[:space:]]*//p' /etc/calamares/settings.conf | tail -1)"

timeout 240 env XDG_RUNTIME_DIR="/run/user/$uid" WAYLAND_DISPLAY=wayland-0 QT_QPA_PLATFORM=wayland calamares -d 2>&1 | sed -u 's/^/calamares: /' &
probe=$!
sleep 30
if kill -0 "$probe" 2>/dev/null; then
  log "calamares is still running 30s after launch"
else
  log "calamares exited within 30s of launch"
fi
wait "$probe" || true
log "the 240s probe window is closed"
