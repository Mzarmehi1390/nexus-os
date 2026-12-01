SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help check-deps config build clean

help:
	@printf '%s\n' 'Nexus OS development targets:' '  make check-deps  Check live-build toolchain' '  make config      Generate Debian live-build configuration' '  make build       Build the bootable amd64 ISO' '  make clean       Remove generated build artifacts'

check-deps:
	@command -v lb >/dev/null || { echo "live-build (lb) is required"; exit 1; }
	@command -v debootstrap >/dev/null || { echo "debootstrap is required"; exit 1; }
	@command -v xorriso >/dev/null || { echo "xorriso is required"; exit 1; }
	@echo "Build dependencies found."

config: check-deps
	@bash auto/config

build:
	@bash scripts/build-iso.sh

clean:
	@sudo lb clean --purge 2>/dev/null || true
	@rm -f *.iso *.img *.manifest *.packages
