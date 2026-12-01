# Nexus OS

Nexus OS is an independent, professional hybrid Linux-based desktop operating system. It retains the Linux kernel while building a coherent Nexus desktop and platform around it.

The product vision and foundational decisions are defined in [docs/MASTER_PROJECT_CONTEXT.md](docs/MASTER_PROJECT_CONTEXT.md).

## Current implementation

The first engineering milestone establishes a Debian live-image build workflow using **Debian 13 (trixie)** and `live-build`. The initial image uses XFCE as a practical, replaceable desktop baseline while Nexus-specific shell components are developed. This is a bootstrap environment, not the finished Nexus desktop.

The image targets amd64 UEFI/BIOS hybrid boot, includes a small `/etc/nexus-release` identity marker and login banner, and provides:
- Linux kernel and Debian live boot
- XFCE desktop, LightDM, NetworkManager, and Thunar
- PipeWire audio stack
- Common firmware and hardware diagnostics
- Git, compiler toolchain, GDB, and basic network diagnostics
- Firefox ESR

AI is intentionally not part of the boot-critical path.

## Build environment

Use a Debian 13 (trixie) amd64 host or VM. Install the build dependencies:

```sh
sudo apt update
sudo apt install --no-install-recommends live-build debootstrap xorriso \
  squashfs-tools grub-pc-bin grub-efi-amd64-bin mtools dosfstools syslinux-utils
```

Build the ISO from the repository root as a normal user:

```sh
make check-deps
make config
make build
```

Or run the guarded entrypoint directly:

```sh
bash scripts/build-iso.sh
```

The build invokes `sudo` for the privileged live-build stage. Generated files are ignored by Git. A SHA-256 checksum is written next to the resulting ISO.

## Testing

The GitHub Actions workflow validates that live-build can generate its configuration on every push to `main` and `engineering/**`, and on pull requests. A successful configuration check is not equivalent to a completed ISO build or a boot test. CI now runs a separate full ISO build after configuration validation in an ephemeral privileged Debian trixie container (live-build needs mount support) and uploads the ISO plus checksum as a short-lived workflow artifact; VM boot testing remains a separate validation step. Package versions currently follow the Debian trixie repositories, so this milestone does not claim bit-for-bit reproducible ISO output.

For a manual boot test, use a disposable VM (for example QEMU/KVM) and attach the generated ISO as a virtual CD-ROM. Do not test an early OS image on a machine containing important data.

## Development commands

| Command | Purpose |
| --- | --- |
| `make check-deps` | Check required build tools |
| `make config` | Generate live-build configuration |
| `make build` | Build the bootable ISO |
| `make clean` | Remove generated build artifacts |

## Project principles

- AI is optional and never receives unrestricted system privileges.
- Normal desktop operation must not depend on network access or AI services.
- Preserve upstream Linux security and update mechanisms.
- Keep the system modular and testable; prefer small, reviewable platform components over a monolithic custom shell.
