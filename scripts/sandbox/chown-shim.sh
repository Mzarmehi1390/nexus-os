#!/bin/sh
# Sandbox-only chown shim copied into a temporary rootfs during a constrained
# build. scripts/configure-rootfs.sh removes it before the image is made.
/usr/bin/chown "$@" 2>/dev/null || true
exit 0
