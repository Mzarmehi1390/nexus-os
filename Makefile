SHELL := /bin/bash
.DEFAULT_GOAL := help

.PHONY: help check-deps config build profile-stage vm-test clean

help:
	@printf '%s\n' 'Nexus OS development targets:' '  make check-deps  Check live-build toolchain' '  make config      Generate Debian live-build configuration' '  make build       Build the bootable amd64 ISO' '  make profile-stage PROFILE=name OUTPUT=/tmp/path  Stage an isolated desktop profile' '  make vm-test ISO=path/to/image.iso  Boot an ISO in QEMU' '  make clean       Remove generated build artifacts'

check-deps:
	@for tool in lb debootstrap xorriso mksquashfs grub-mkstandalone mcopy mkfs.vfat isohybrid; do \
		command -v "$$tool" >/dev/null || { echo "Required build tool missing: $$tool"; exit 1; }; \
	done
	@echo "Build dependencies found."

config: check-deps
	@bash auto/config

build: check-deps
	@bash scripts/build-iso.sh

profile-stage:
	@test -n "$(PROFILE)" || { echo "Usage: make profile-stage PROFILE=name OUTPUT=/tmp/path"; exit 2; }
	@test -n "$(OUTPUT)" || { echo "Usage: make profile-stage PROFILE=name OUTPUT=/tmp/path"; exit 2; }
	@python3 scripts/prepare_desktop_profile.py --profile "$(PROFILE)" --output "$(OUTPUT)"

vm-test:
	@test -n "$(ISO)" || { echo "Usage: make vm-test ISO=path/to/image.iso"; exit 2; }
	@bash scripts/test-iso-vm.sh "$(ISO)"

clean:
	@sudo lb clean --purge 2>/dev/null || true
	@rm -f *.iso *.img *.manifest *.packages *.sha256
