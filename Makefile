SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help check-deps config build clean

help:
	@printf '%s\n' 'Nexus OS development targets:' '  make check-deps  Check live-build toolchain' '  make config      Generate Debian live-build configuration' '  make build       Build the bootable amd64 ISO' '  make clean       Remove generated build artifacts'

check-deps:
	@for tool in lb debootstrap xorriso mksquashfs grub-mkstandalone mcopy mkfs.vfat isohybrid; do \
		command -v "$$tool" >/dev/null || { echo "Required build tool missing: $$tool"; exit 1; }; \
	done
	@echo "Build dependencies found."

config: check-deps
	@bash auto/config

build: check-deps
	@bash scripts/build-iso.sh

clean:
	@sudo lb clean --purge 2>/dev/null || true
	@rm -f *.iso *.img *.manifest *.packages *.sha256
