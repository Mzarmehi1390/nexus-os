#!/usr/bin/env bash
# Shared helpers for Nexus M1 build scripts.
# shellcheck shell=bash

set -euo pipefail

log() {
    printf '[nexus] %s\n' "$*" >&2
}

die() {
    printf '[nexus] ERROR: %s\n' "$*" >&2
    exit 1
}

need_cmd() {
    command -v "$1" >/dev/null 2>&1 || die "required command not found: $1"
}

repo_root() {
    local dir
    dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
    printf '%s\n' "$dir"
}

# Read package names from config/base/packages.list (ignore comments/blank lines).
read_packages() {
    local list_file="$1"
    [ -f "$list_file" ] || die "package list not found: $list_file"
    sed -e 's/#.*//' -e 's/[[:space:]]//g' "$list_file" | awk 'NF' | paste -sd, -
}
